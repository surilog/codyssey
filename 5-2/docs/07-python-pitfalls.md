# 07. 파이썬에서 걸려 넘어진 것들

알고리즘보다 파이썬 문법이나 실행 환경 때문에 막힌 것들입니다.


## 참과 거짓: 무엇이 거짓인가

파이썬의 `if`는 `True`/`False`만 보는 게 아니라 값 자체를 참/거짓으로 판정합니다.

| 거짓인 값 | 참인 값 |
|---|---|
| `None`, `0`, `""`, `[]`, `{}`, `set()` | 그 밖의 거의 모든 값 |
| | `[""]`, `"none"`, `" "`, `[0]` |

### 함정 1: `['']`는 참이다

`commit ""`을 입력하면 `args`는 `['']`입니다. 빈 문자열 **하나가 든** 리스트라 비어 있지 않아서 참입니다.

```python
args = ['']
not args                          # False → if not args: 로는 못 막음
message = " ".join(args).strip()  # ""
not message                       # True  → 이걸 검사해야 함
```

> **헷갈렸던 점:** `if not args`는 **리스트가 비었는지**만 봅니다. 그 안의 **글자가 비었는지**는 안 봅니다. 검사할 대상은 합친 메시지 문자열이고, `strip()`까지 하면 `commit "   "`(공백만)도 막을 수 있습니다.

### 함정 2: 문자열 `"none"`은 참이다

`status` 명령을 처음 짤 때 이런 방어 코드를 썼습니다.

```python
current_branch = self.repo.head if self.repo.head in self.repo.branches else "none"
current_commit_hash = self.repo.branches[current_branch] if current_branch in self.repo.branches else "none"
message = self.repo.commits[current_commit_hash].message if current_commit_hash else "No commits yet."
```

head가 branches에 없으면 `current_commit_hash`가 문자열 `"none"`이 되는데, 비어 있지 않은 문자열은 **참**이라 다음 줄에서 `commits["none"]`을 꺼내다 `KeyError`가 납니다. 에러를 막으려던 코드가 오히려 에러 경로를 만든 셈입니다.

**배운 것:** "없음"을 표현할 때는 문자열 `"none"` 대신 `None`을 쓰세요. `None`은 거짓이라 `if`로 바로 걸러집니다. 그리고 실제로 일어나지 않는 경우를 위한 방어 코드는 넣지 않는 편이 더 안전합니다.

## 따옴표와 `shlex`

```python
"commit Add login".split()          # ['commit', 'Add', 'login']
shlex.split('commit "Add login"')   # ['commit', 'Add login']     ← 따옴표 안은 한 덩어리
shlex.split('commit "unclosed')     # ValueError (따옴표가 안 닫힘)
```

`commit Add login`처럼 따옴표 없이 입력해도 메시지가 `Add login`이 되는 건 `" ".join(args)`가 다시 붙여 주기 때문입니다.

> **잘 모르는 점:** 공백을 여러 칸 넣으면 한 칸으로 줄어듭니다. `shlex`가 공백 덩어리를 경계로 자르고 `join`은 한 칸으로만 붙이기 때문입니다.
>
> ```text
> commit Add   login     → 메시지 "Add login"     (3칸 → 1칸)
> commit "Add   login"   → 메시지 "Add   login"   (따옴표 안은 그대로)
> ```


## 계산과 출력을 나누면 테스트가 쉽다

`MiniGit.execute()`는 `print` 없이 **문자열을 돌려주기만** 하고, 출력은 `main()`만 합니다.

```python
g = MiniGit()
g.execute("init Alice")
assert g.execute("SWITCH nope") == "Unknown branch: nope"   # 결과를 바로 확인
```

`python main.py --check`가 가능한 이유입니다. 함수 안에서 `print`를 했다면 결과를 받아서 비교하기 어렵습니다.

## 딕셔너리로 명령 고르기 (디스패치)

```python
self.handlers = {"branch": self.cmd_branch, "commit": self.cmd_commit, ...}
return self.handlers[cmd](args)
```

긴 `if/elif` 대신 딕셔너리에서 함수를 바로 꺼냅니다. 새 명령(`status`)을 추가할 때 고칠 곳이 **두 군데**(딕셔너리 한 줄 + 함수 하나)뿐이고, init 확인이나 대소문자 처리는 `execute`가 모든 명령에 공통으로 해 줍니다.

## 모듈로 나누기

`main.py` 하나(580줄)를 기능별 7개 파일로 나눴습니다. 원칙은 두 가지입니다.

- **의존은 한 방향으로만.** `main → cli → repository → commit_graph`처럼 흐르고 거꾸로 가져오지 않습니다. 서로 가져오면(순환 import) 파이썬이 불러오는 도중 에러가 날 수 있습니다.
- **알고리즘 모듈은 독립적으로.** `commit_graph`, `sorting`, `search_index`, `diff`는 다른 파일을 가져오지 않아서 따로 읽고 테스트할 수 있습니다.

같은 폴더의 파일은 `from cli import MiniGit`처럼 가져옵니다. 파이썬은 실행한 스크립트(`main.py`)가 있는 폴더를 import 경로에 넣기 때문에, 다른 폴더에서 `python 5-2/main.py`로 실행해도 동작합니다.
