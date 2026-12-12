# search_index.py 트러블슈팅

`search_index.py`를 공부하면서 나온 질문들을, **원래 코드와 바꾼 코드를 직접 실행해서** 비교한 기록입니다. 프로젝트 파일은 고치지 않고, `InvertedIndex`를 상속해 바꾼 버전을 따로 만들어 실행했습니다.

기본 커밋은 셋입니다.

```python
from cli import MiniGit
g = MiniGit()
for s in ["init Alice", 'commit "Fix login."', 'commit "Add login feature"', 'commit "login login again"']:
    g.execute(s)
```

정상 색인은 이렇게 생겼습니다. **모든 목록이 커밋을 만든 순서**로 쌓여 있습니다.

```python
{"login":   ["b05b688", "e2c93ca", "1c874c8"],   # Fix login. / Add login feature / login login again
 "fix":     ["b05b688"],
 "add":     ["e2c93ca"],
 "feature": ["e2c93ca"],
 "again":   ["1c874c8"]}
```

## 한눈에 보기

| # | 함수 | 바꾼 것 | 결과 | 문제의 종류 |
|---|---|---|---|---|
| 1 | `add` | 집합 `{ }` 대신 리스트 `[ ]` | 같은 커밋이 결과에 **두 번** | 틀린 결과 |
| 2 | `add`, `search_keyword` | `normalize` 없이 `lower()`만 | `Fix login.`을 `login`으로 **못 찾음** | 틀린 결과 |
| 3 | `search_keyword` | 저장할 때만 `normalize` | `search "login."`이 **아무것도 못 찾음** | 틀린 결과 |
| 4 | `add` | 빈 문자열을 안 거름 (지금 코드) | 색인에 `""` 키가 생김, 결과는 정상 | 쓸모없는 데이터 |
| 5 | `search_keyword` | 공백뿐, 문장부호뿐인 검색어 | `[]` (정상). 지키는 줄이 서로 다름 | 경계값 확인 |
| 6 | `search_keyword` | 교집합을 `set & set`으로 | 결과 **순서가 뒤섞임** | 다른 결과 |
| 7 | `search_keyword` | 검색어 단어 순서 바꾸기 | 결과 같음 (정상) | 경계값 확인 |
| 8 | `search_author` | 작성자 대소문자 | `alice`로 `Alice`를 못 찾음 | 설계상 한계 |

---

## add

### 1. 집합 `{ }` 대신 리스트 `[ ]`로 모으면

```python
words = {normalize(w) for w in commit.message.split()}   # 원래: 집합
words = [normalize(w) for w in commit.message.split()]   # 바꾼 것: 리스트
```

| | 집합 (원래) | 리스트 |
|---|---|---|
| `login login again`의 `words` | `{"login", "again"}` | `["login", "login", "again"]` |
| `by_keyword["login"]` 길이 | 3 | **4** (같은 해시가 두 번) |
| `search login` | `Found 3 commit(s)` | `Found 4 commit(s)`, 마지막 줄이 두 번 |

```text
Found 4 commit(s):
- b05b688: Fix login.
- e2c93ca: Add login feature
- 1c874c8: login login again
- 1c874c8: login login again      ← 중복
```

**원인:** 리스트는 같은 값을 두 번 담습니다. 한 메시지에 같은 단어가 두 번 나오면 그 커밋 해시가 두 번 `append`됩니다.


**해결:** 27줄의 괄호 모양 하나가 중복 방지를 맡고 있습니다. "같은 단어 두 번 등록 방지"라는 주석이 그 이유입니다.

### 2. `normalize` 없이 `lower()`만 쓰면

```python
words = {normalize(w) for w in ...}   # 원래: 소문자 + 양 끝 문장부호 제거
words = {w.lower() for w in ...}      # 바꾼 것: 소문자만
```

| | 원래 | `lower()`만 |
|---|---|---|
| 색인 키 | `login`, `fix`, ... | **`login.`**, `fix`, `login`, ... |
| `search login` | 3개 (Fix login. 포함) | 2개 (**Fix login. 빠짐**) |

**원인:** `"Fix login."`을 자르면 `"login."`이 마침표째 남습니다. 딕셔너리는 키가 **완전히 같아야** 찾으니 `"login"`과 `"login."`은 다른 단어입니다.

**해결:** 과제의 최소 기준(공백 분리 + 소문자)만으로는 문장부호가 붙은 단어를 못 찾습니다. 정규화를 한 단계 더 한 이유입니다.

### 3. 저장할 때만 `normalize`하면

`add`는 그대로 두고, `search_keyword`만 `lower()`로 바꿨습니다.

| 검색어 | 원래 (양쪽 다 `normalize`) | 저장할 때만 |
|---|---|---|
| `"login."` | 3개 | **0개** |

**원인:** 색인에는 다듬어진 `"login"`이 있는데, 검색어는 `"login."` 그대로 찾으러 갑니다.

**해결:** 정규화는 **저장과 검색에 똑같이** 해야 합니다. 그래서 `normalize`를 함수 하나로 묶어 양쪽에서 씁니다. 따로 쓰면 언젠가 한쪽만 고치게 됩니다.

## search_keyword

### 4. 공백뿐, 문장부호뿐인 검색어

둘 다 `[]`을 돌려주지만, **지켜 주는 줄이 다릅니다.**

| 검색어 | 33줄 후 `words` | 34줄 후 | 돌려주는 곳 |
|---|---|---|---|
| `"  "` | `set()` (`split()`이 이미 아무것도 안 줌) | `[]` | 36줄 |
| `"-"` | `{""}` | `[]` ← **34줄이 지움** | 36줄 |
| `"login"` | `{"login"}` | `["login"]` | 41줄 |

> **처음 답:** `search "  "`을 지켜 주는 건 34줄 → 실제로는 **35~36줄**(`if not words: return []`)입니다. 공백뿐인 문자열은 `split()`부터 빈 결과라 34줄은 할 일이 없습니다. 34줄이 일하는 건 문장부호뿐인 검색어일 때입니다.

**35~36줄이 없으면:** 다음 줄 `words[0]`에서 `IndexError: list index out of range`가 납니다.

### 6. 교집합을 `set & set`으로 하면

순서 차이가 잘 보이도록 커밋 다섯 개로 실험했습니다.

```text
login 목록: Add login, Fix login, Fix login again    (만든 순서)
fix 목록:   Fix login, Fix feature, Fix login again  (만든 순서)
```

| 방법 | 결과 |
|---|---|
| 리스트를 훑고 set으로 확인 (원래) | `Fix login`, `Fix login again` (만든 순서) |
| `set(a) & set(b)` | `Fix login again`, `Fix login` (**뒤섞임**) |

`set`의 순서는 실행할 때마다 달라질 수 있어서, 같은 검색을 해도 결과 순서가 바뀔 수 있습니다.

**원래 코드가 순서를 지키는 방법:**

```python
keep = set(self.by_keyword.get(w, []))     # 찾는 쪽: set
result = [h for h in result if h in keep]  # 훑는 쪽: 리스트
```

`search login fix`에서 `login → [a, b, c]`(만든 순서), `fix → [c, a]`라고 해 봅시다.

```python
keep = {"c", "a"}                            # 두 번째 목록: set (순서 없어도 됨)
[h for h in ["a", "b", "c"] if h in keep]    # 첫 번째 목록을 차례로 훑음
# → ["a", "c"]   만든 순서 그대로
```

결과의 순서는 **훑는 쪽(첫 리스트)** 이 정합니다. set은 "들어 있나?" 확인만 하니 순서가 없어도 괜찮고, 확인이 O(1)이라 빠릅니다.

| 역할 | 자료구조 | 맡는 것 |
|---|---|---|
| 훑는 쪽 | 리스트 | 순서 |
| 찾는 쪽 | set | 속도 (O(1) 확인) |

이 구조가 [05. 역색인](../05-inverted-index.md) 표의 O(a + b)입니다. 이중 반복문이면 O(a × b)입니다.

### 7. 검색어 단어 순서를 바꾸면

```text
search "login fix"  →  Fix login, Fix login again
search "fix login"  →  Fix login, Fix login again     ← 같음
```

`words`는 집합이라 `words[0]`이 어떤 단어일지 정해져 있지 않습니다. 그래도 결과가 같은 이유는 **모든 목록이 처음부터 만든 순서로 쌓여 있기 때문**입니다. 어느 목록에서 출발하든, 만든 순서인 목록에서 일부만 남기니 결과도 만든 순서입니다. `add`가 커밋마다 끝에 붙이기(`append`)만 해서 생기는 성질입니다.



---



## 정리

| # | 바꾼 곳 | 에러가 나나? | 무엇이 깨지나 |
|---|---|---|---|
| 1 | 집합 → 리스트 | 안 남 | 결과 중복 |
| 2 | `normalize` 빼기 | 안 남 | 문장부호 붙은 단어를 못 찾음 |
| 3 | 한쪽만 `normalize` | 안 남 | 다듬은 검색어를 못 찾음 |
| 4 | `""` 안 거르기 | 안 남 | 쓸모없는 키 (결과는 정상) |
| 5 | 35~36줄 빼기 | 남 (`IndexError`) | 빈 검색어 처리 |
| 6 | `set & set` | 안 남 | 결과 순서 |
| 7 | 검색어 순서 | 안 남 | 아무것도 (정상) |


[commit_graph.md](commit_graph.md)와 마찬가지로 대부분 **에러 없이 결과만 달라집니다.** 역색인은 특히 "저장할 때 정한 규칙"과 "검색할 때 쓰는 규칙"이 같아야 동작합니다. 2, 3, 8번이 모두 그 규칙이 어긋난 경우입니다.
