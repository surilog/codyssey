# cli.py 트러블슈팅

`cli.py`를 공부하면서 나온 질문들을, **원래 코드와 바꾼 코드를 직접 실행해서** 비교한 기록입니다. 프로젝트 파일은 고치지 않고, 함수를 복사해 한 줄만 바꾼 버전을 따로 실행했습니다.

## 한눈에 보기

| # | 함수 | 바꾼 것 / 넣은 입력 | 결과 | 문제의 종류 |
|---|---|---|---|---|
| 1 | `execute` | `LOG` (대문자) | `log`로 동작 | 경계값 확인 |
| 2 | `execute` | `init` 처리를 문지기 아래로 | `Unknown command: init` | 기능 마비 |
| 3 | `execute` | 73줄 `(args)` 빼기 | `<bound method ...>` 출력 | 조용히 틀림 |
| 4 | `execute`, `cmd_commit` | 빈 줄, 안 닫힌 따옴표, 빈 메시지 | `""`, `Invalid args` | 경계값 확인 |
| 5 | `cmd_log` | `merge_sort` → `quick_sort` | 같은 작성자 순서가 뒤섞임 | 안정성 깨짐 |
| 6 | `cmd_path` | `_check_commit`이 `None` 대신 `""` | 동작 같음 | 경계값 확인 |
| 7 | `cmd_benchmark` | `benchmark 0` | `Invalid args` | 경계값 확인 |

---

## execute

### 1. 명령어를 대문자로 치면

```text
LOG   (init 전)  →  Not initialized. Run: init <user_name>
LOG   (init 후)  →  No commits yet.
```


61줄 `tokens[0].lower()`가 명령어만 소문자로 바꿉니다. `args`는 그대로라 커밋 메시지나 작성자 이름의 대소문자는 유지됩니다.

### 2. `init` 처리를 문지기 아래로 옮기면

```text
init Alice  →  Unknown command: init
```

| 순서 | 줄 | `init Alice` |
|---|---|---|
| 1 | 69줄 `cmd not in self.handlers` | `init`이 `handlers`에 없음 → **여기서 끝** |
| 2 | 71줄 `self.repo is None ...` | 도달 안 함 |



**결론:** 어느 줄에서 막히든 `init`을 **영원히 실행할 수 없습니다.** 저장소를 만드는 명령이 "저장소가 있어야 통과"하는 문지기 뒤에 있으면 안 됩니다. 그래서 `init`만 `handlers` 밖에서, 문지기 **앞**에서 따로 처리합니다.

### 3. 73줄에서 `(args)`를 빼면

```python
return self.handlers[cmd](args)   # 원래: 꺼내서 실행
return self.handlers[cmd]         # 바꾼 것: 꺼내기만
```

```text
log  →  <bound method MiniGit.cmd_log of <cli.MiniGit object at 0x0000019112C3BF80>>
```

> **헷갈렸던 점:** 괄호 없으면 찾기만 해서 함수 자체를 출력하는 것 → 맞습니다.

```python
def hello():
    return "안녕"

print(hello)     # <function hello at 0x...>   ← 함수 자체 (버튼을 가리키기만)
print(hello())   # 안녕                         ← 실행 결과 (버튼을 누름)
```

| | 괄호 없음 | 괄호 있음 |
|---|---|---|
| `__init__` 29~41줄 | **담아 두기** ✅ | 시작하자마자 실행돼 버림 ❌ |
| `execute` 73줄 | 꺼내기만 함 ❌ | **꺼내서 실행** ✅ |
| `cmd_log` 116줄 `keys[...]` | **정렬 함수에 건네기** ✅ | 실행 결과를 건네서 틀림 ❌ |

**담거나 건넬 때는 괄호 없이, 실행할 때는 괄호를 붙입니다.** 에러 없이 이상한 글자만 나와서 놓치기 쉽습니다. `0x...`는 메모리 주소라 실행할 때마다 달라집니다.

### 4. 빈 줄, 안 닫힌 따옴표, 빈 메시지

| 입력 | 결과 | 지켜 주는 줄 |
|---|---|---|
| (엔터만) | `""` | 59~60줄. 없으면 `tokens[0]`에서 `IndexError` |
| `commit "Fix` | `Invalid args` | 57~58줄. `shlex.split`의 `ValueError`를 잡음 |
| `commit ""` | `Invalid args` | 96~99줄. `['']`은 참이라 **합친 문자열**을 검사 |
| `commit "   "` | `Invalid args` | 96줄 `.strip()`이 공백을 지움 |

## cmd_log

### 5. `merge_sort` 대신 `quick_sort`를 쓰면

Alice 커밋 c1~c5, Bob 커밋 c6~c8을 만들고 `--sort-by=author`로 정렬했습니다.

```text
merge_sort:  c1, c2, c3, c4, c5, c6, c7, c8
quick_sort:  c4, c5, c1, c2, c3, c6, c7, c8   ← Alice 안의 순서가 뒤섞임
```



작성자 이름 순서는 둘 다 맞습니다. 차이는 **같은 작성자 안의 순서**입니다. `self.repo.commits.values()`는 만든 순서이고, 안정 정렬인 `merge_sort`만 그 순서를 지킵니다(115줄 주석). [sorting.md](sorting.md) 2번과 같은 이야기가 실제 명령에서 드러나는 곳입니다.

## cmd_path

### 6. `_check_commit`이 `None` 대신 `""`를 돌려주면

```text
path 738344f 5abea86  →  Path: 738344f -> 5abea86   (정상)
path zzz 738344f      →  Unknown commit: zzz        (정상)
```


```python
bool(None)   # False
bool("")     # False
```

`if err := ...`는 값이 참인지 거짓인지만 봅니다. `None`과 `""`는 둘 다 거짓이라 통과합니다. `None`을 쓰는 건 "문제없음"을 분명히 보여 주는 관례입니다.

| 값 | 참/거짓 |
|---|---|
| `None`, `""`, `[]`, `0` | 거짓 |
| `"Unknown commit: zzz"`, `['']`, `[0]` | **참** |

**`:=` (바다코끼리 연산자)** 는 "변수에 넣으면서 동시에 검사"입니다.

```python
if err := self._check_commit(h):   # 한 줄로
    return err

err = self._check_commit(h)        # 풀어 쓰면
if err:
    return err
```

## cmd_benchmark

### 7. `benchmark 0`

```text
benchmark 0  →  Invalid args
```


`"0".isdigit()`은 참이지만 `int("0") > 0`이 거짓이라 `and` 전체가 거짓입니다. `all`은 하나라도 거짓이면 거짓이라 `not all(...)`이 참이 됩니다.

**덤:** 인자 없는 `benchmark`는 `all([])`이 **참**("거짓인 게 하나도 없음")이라 178줄을 통과하고, 180줄 `[] or [100, 500, 1000, 2000]`이 기본 크기를 넣습니다.

---

## 정리

| # | 바꾼 곳 | 에러가 나나? | 무엇이 깨지나 |
|---|---|---|---|
| 1 | 대문자 명령 | 안 남 | 아무것도 (정상) |
| 2 | `init` 위치 | 안 남 | `init`이 영원히 안 됨 |
| 3 | `(args)` 빼기 | 안 남 | 결과 대신 함수 정보 출력 |
| 4 | 빈 입력들 | 안 남 | 아무것도 (각 줄이 막아 줌) |
| 5 | `quick_sort` | 안 남 | 같은 작성자 안의 순서 |
| 6 | `""` 돌려주기 | 안 남 | 아무것도 (둘 다 거짓) |
| 7 | `benchmark 0` | 안 남 | 아무것도 (정상 거절) |

`cli.py`는 **문지기의 순서**가 중요합니다. 빈 줄 → 따옴표 → `init` → 모르는 명령 → 저장소 없음 순서로 걸러 낸 덕분에, 아래 `cmd_*` 함수들은 "저장소가 있다"고 믿고 바로 일할 수 있습니다. 2번처럼 순서가 바뀌면 에러 없이 기능이 통째로 막힙니다.
