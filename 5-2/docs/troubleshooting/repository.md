# repository.py 트러블슈팅: 첫 커밋의 부모가 `[None]`이 되면

`repository.py`의 `commit()`에 있는 이 한 줄이 왜 필요한지, **있을 때와 없을 때를 직접 실행해서** 비교한 기록입니다.

```python
parents = [parent] if parent else []
```

## 1. 이 줄이 하는 일

```python
def commit(self, message, extra_parent=None):
    parent = self.branches[self.head]          # ① 현재 브랜치가 가리키는 커밋
    parents = [parent] if parent else []       # ② 부모 목록 만들기  ← 이 줄
    ...
```

**`parent`와 `parents`는 다른 변수입니다.**

| 변수 | 뜻 | init 직후 값 |
|---|---|---|
| `parent` (s 없음) | 부모 **하나** | `None` |
| `parents` (s 있음) | 부모 **목록** | 이 줄이 있으면 `[]`, 없으면 `[None]` |

**init 직후 `parent`가 왜 `None`인가요?** 아직 커밋을 한 번도 안 했기 때문입니다. `Repository.__init__`에 처음부터 이렇게 적혀 있습니다.

```python
self.branches = {"main": None}   # main 이름표는 있는데, 가리킬 커밋이 아직 없음
```

## 2. 있을 때 vs 없을 때 비교

| | 줄이 **있을 때** | 줄이 **없을 때** (`parents = [parent]`) |
|---|---|---|
| 첫 커밋의 `parents` | `[]` | `[None]` |
| 길이 | 0 | **1** |
| 뜻 | "부모가 없음" | "부모가 1명 있는데 이름이 None" |
| 두 번째 커밋부터 | 정상 | 정상 (parent가 해시라서) |
| `log` | 정상 | `KeyError: None` |
| `ancestors` | 정상 | `KeyError: None` |
| `path` | 정상 | `KeyError: None` |
| `status`, `search` | 정상 | 정상 (그래프를 안 따라가서) |

**핵심:** `[None]`은 빈 리스트가 아닙니다. 길이가 1이라서 다른 함수들은 "부모가 하나 있다"고 믿고 `None`이라는 부모를 찾으러 갑니다. 하지만 `commits`에는 해시만 키로 있으니 `commits[None]`에서 `KeyError`가 납니다.

`if parent`에서 `None`은 **거짓**이라 `[]`이 선택됩니다 ([07. 파이썬 함정](../07-python-pitfalls.md)의 "참과 거짓" 참고).

```python
>>> parent = None
>>> [parent]                          # [None]
>>> len([parent])                     # 1
>>> [parent] if parent else []        # []
```

## 3. 재현 방법

프로젝트 파일은 건드리지 않고, 실행 중에만 `commit()`을 고장 난 버전으로 바꿔치기해서 실험했습니다.

```python
from datetime import datetime
from repository import Repository
from commit_graph import Commit
from cli import MiniGit

def broken_commit(self, message, extra_parent=None):
    parent = self.branches[self.head]
    parents = [parent]                       # ← if parent else [] 를 뺀 버전
    if extra_parent:
        parents.append(extra_parent)
    c = Commit(self._new_hash(message), message, self.user, datetime.now(),
               parents, self.head, len(self.commits))
    self.commits[c.hash] = c
    self.branches[self.head] = c.hash
    self.index.add(c)
    return c

Repository.commit = broken_commit            # 실행 중에만 교체 (파일은 그대로)
g = MiniGit()
for s in ["init Alice", "commit A", "commit B"]:
    print(g.execute(s))
```

`5-2` 폴더에서 `python`을 켜고 위 코드를 붙여 넣은 뒤 `g.execute("log")` 등을 실행하면 똑같이 재현됩니다.

## 4. 실행 결과

### 줄이 있을 때 (정상)

```text
> commit A → [main a9296dc] A
> commit B → [main 786bb5e] B
  A: parents=[] len=0
  B: parents=['a9296dc'] len=1
> log
commit a9296dc (Alice, ...) [main]
A
commit 786bb5e (Alice, ...) [main]
B
> ancestors 786bb5e
Found 1 ancestor(s):
- a9296dc: A
> path a9296dc 786bb5e
Path: a9296dc -> 786bb5e
```

### 줄이 없을 때 (에러)

커밋 자체는 성공합니다. **문제는 커밋할 때가 아니라 나중에 그래프를 따라갈 때 터집니다.** 그래서 원인을 찾기가 더 어렵습니다.

```text
> commit A → [main a9296dc] A          ← 성공처럼 보임
> commit B → [main 786bb5e] B
  A: parents=[None] len=1              ← 이미 잘못 저장됨
  B: parents=['a9296dc'] len=1
```

**`log`:**
```text
  File "cli.py", line 107, in cmd_log
    return "\n".join(format_commit(c) for c in topological_order(self.repo.commits))
  File "commit_graph.py", line 43, in topological_order
    children[p].append(h)
    ~~~~~~~~^^^
KeyError: None
```

**`ancestors 786bb5e`:**
```text
  File "cli.py", line 133, in cmd_ancestors
    found = find_ancestors(self.repo.commits, args[0])
  File "commit_graph.py", line 119, in find_ancestors
    queue.extend(commits[h].parents)
                 ~~~~~~~^^^
KeyError: None
```

**`path a9296dc 786bb5e`:**
```text
  File "commit_graph.py", line 93, in shortest_path
    adj = build_undirected(commits)
  File "commit_graph.py", line 68, in build_undirected
    adj[p].add(h)
    ~~~^^^
KeyError: None
```

**`status`** 는 정상으로 나옵니다. 그래프를 따라가지 않고 현재 브랜치의 커밋 하나만 보기 때문입니다.

## 5. 에러를 읽는 법 (트레이스백)

트레이스백은 **아래에서 위로** 읽습니다. 맨 아래 줄이 "무엇이 터졌나", 그 위가 "어디서 터졌나", 더 위가 "누가 불렀나"입니다.

```text
KeyError: None                  ← 1. 무엇: 딕셔너리에 None이라는 키가 없다
commit_graph.py, line 43        ← 2. 어디: children[p]에서
    children[p].append(h)
cli.py, line 107, in cmd_log    ← 3. 누가: log 명령이 topological_order를 불렀다
```

`KeyError: None`을 보면 이렇게 추리합니다.

1. "딕셔너리를 `None`으로 찾았다" → `p`가 `None`이었다.
2. `p`는 `c.parents`에서 꺼낸 값이다 → 어떤 커밋의 `parents`에 `None`이 들어 있다.
3. `parents`를 만드는 곳은 `repository.py`의 `commit()` → 첫 커밋에서 `parent`가 `None`인 채로 리스트에 들어갔다.

**에러가 난 줄(`commit_graph.py`)과 원인이 있는 줄(`repository.py`)이 다른 파일입니다.** 트러블슈팅에서는 이런 경우가 흔합니다. 터진 곳을 고치는 게 아니라 **잘못된 값이 처음 만들어진 곳**까지 거슬러 올라가야 합니다.

## 6. 세 함수가 각각 왜 터지나

### `topological_order` (log)

```python
children = {h: [] for h in commits}      # 키: a9296dc, 786bb5e (None은 없음)
for h, c in commits.items():
    for p in c.parents:                  # A의 parents = [None] → p = None
        children[p].append(h)            # children[None] → KeyError
```

### `find_ancestors` (ancestors)

```python
queue = deque(commits[start].parents)    # B에서 시작 → 큐: [a9296dc]
h = queue.popleft()                      # h = a9296dc (A)
queue.extend(commits[h].parents)         # A의 parents [None] → 큐: [None]
h = queue.popleft()                      # h = None
queue.extend(commits[h].parents)         # commits[None] → KeyError
```

B에서 시작하면 A까지는 잘 갑니다. A의 부모 `None`을 따라가려는 순간 터집니다.

### `build_undirected` (path)

```python
adj = {h: set() for h in commits}        # 키: a9296dc, 786bb5e
for h, c in commits.items():
    for p in c.parents:                  # p = None
        adj[h].add(p)                    # adj[A].add(None) → 여기는 성공
        adj[p].add(h)                    # adj[None] → KeyError
```

## 7. 해결과 교훈

**해결:** "부모가 없으면 목록에 넣지 않는다."

```python
parents = [parent] if parent else []
```

**교훈**

- **"없음"을 리스트에 넣으면 "있음"이 된다.** `[None]`은 길이 1입니다. 없는 것은 빈 리스트 `[]`로 표현해야 합니다.
- **잘못된 값은 만드는 곳에서 막는다.** `commit_graph.py`의 세 함수마다 `if p is None: continue`를 넣어도 에러는 사라지지만, 고칠 곳이 셋이 되고 앞으로 새 함수를 만들 때마다 또 넣어야 합니다. `repository.py` 한 곳에서 막으면 한 줄로 끝납니다.
- **에러가 난 곳과 원인이 있는 곳은 다를 수 있다.** 트레이스백 맨 아래에서 시작해, 그 값이 어디서 왔는지 거슬러 올라갑니다.
