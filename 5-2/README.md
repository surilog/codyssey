# Mini Git

Git의 핵심 구조인 **커밋 그래프(DAG)** 를 직접 구현한 CLI 프로그램입니다.
커밋, 브랜치, 로그, 최단 경로, 조상 탐색, 검색, 정렬을 그래프 탐색, 정렬 알고리즘, 역색인으로 구현했습니다.
그래프 라이브러리와 파이썬 표준 정렬 API 없이 직접 만들었습니다.

- 개발 환경: Python 3.10 이상, 외부 라이브러리 없음
- 데이터는 메모리에만 저장됩니다 (프로그램을 끄면 사라짐)

## 실행

```bash
python main.py            # mini-git> 프롬프트에서 명령 입력, exit 또는 quit로 종료
python main.py --check    # 핵심 알고리즘 자가 점검 (성공하면 "self check OK")
```

## 파일 구조

| 파일 | 역할 |
|---|---|
| `main.py` | 엔트리 포인트. REPL 루프와 자가 점검 |
| `cli.py` | `MiniGit`. 명령 한 줄을 파싱하고 실행해서 결과 문자열을 돌려줌 |
| `repository.py` | `Repository`. 커밋 보관함(해시맵), 브랜치, HEAD |
| `commit_graph.py` | `Commit` 노드와 그래프 알고리즘(위상 정렬, 최단 경로, 조상 탐색) |
| `search_index.py` | 역색인(`InvertedIndex`)과 단어 정규화 |
| `sorting.py` | 병합, 퀵, 삽입 정렬과 성능 비교 |
| `diff.py` | 줄 단위 diff (LCS 동적 계획법) |

의존 방향은 한쪽으로만 흐릅니다. `commit_graph`, `search_index`, `sorting`, `diff`는 다른 파일에 의존하지 않는 독립 모듈입니다.

```
main → cli → repository → commit_graph
        │         └─────→ search_index
        ├──→ sorting
        └──→ diff
```

## 명령어

명령어는 대소문자를 구분하지 않습니다. 공백이 들어간 인자는 따옴표로 감쌉니다.

| 명령 | 설명 |
|---|---|
| `init <user_name>` | 저장소 초기화. `main` 브랜치와 HEAD 설정, 현재 사용자 지정 |
| `branch <name>` | 현재 HEAD 커밋을 가리키는 새 브랜치 생성 |
| `switch <name>` | HEAD를 해당 브랜치로 이동 |
| `commit <message>` | 현재 HEAD를 부모로 하는 새 커밋 생성, 역색인 갱신 |
| `log` | 부모가 항상 자식보다 먼저 나오는 순서로 전체 커밋 출력 |
| `log --sort-by=date\|author` | 날짜 또는 작성자 기준으로 정렬해서 출력 |
| `path <commit1> <commit2>` | 두 커밋 사이 최단 경로. 없으면 `No path` |
| `ancestors <commit>` | 해당 커밋에서 도달 가능한 모든 조상 |
| `search <keyword>` | 메시지에 키워드가 있는 커밋. 여러 단어면 모두 포함한 커밋 |
| `search --author=<name>` | 해당 작성자의 커밋 |
| `status` | 현재 브랜치, HEAD 커밋, 사용자 |
| `merge <branch>` | (보너스) 부모가 2개인 merge 커밋 생성 |
| `diff <file1> <file2>` | (보너스) 두 텍스트 파일을 줄 단위로 비교 |
| `benchmark [크기 ...]` | (보너스) 정렬 3종 실행 시간 비교 |

에러 메시지는 `Invalid args`, `Unknown branch: <name>`, `Unknown commit: <hash>`, `Unknown command: <cmd>`, `Not initialized. Run: init <user_name>`으로 통일했습니다.

## 실행 예시

해시는 커밋 순번, 사용자, 메시지로 만들기 때문에 같은 순서로 입력하면 같은 해시가 나옵니다.

```text
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice
mini-git> commit "Initial commit"
[main 87b09d2] Initial commit
mini-git> branch feature
Created branch: feature
mini-git> switch feature
Switched to branch: feature
mini-git> commit "Add login feature"
[feature e2c93ca] Add login feature
mini-git> switch main
Switched to branch: main
mini-git> commit "Add payment feature"
[main 101fa47] Add payment feature
mini-git> log
commit 87b09d2 (Alice, 2026-11-23 13:06:51) [main]
Initial commit
commit e2c93ca (Alice, 2026-11-23 13:06:51) [feature]
Add login feature
commit 101fa47 (Alice, 2026-11-23 13:06:51) [main]
Add payment feature
mini-git> merge feature
[main 51dd8f5] Merge branch 'feature' into main
mini-git> path e2c93ca 101fa47
Path: e2c93ca -> 51dd8f5 -> 101fa47
mini-git> ancestors 51dd8f5
Found 3 ancestor(s):
- 101fa47: Add payment feature
- e2c93ca: Add login feature
- 87b09d2: Initial commit
mini-git> search "login feature"
Found 1 commit(s):
- e2c93ca: Add login feature
```

merge 후에는 `e2c93ca`에서 `101fa47`로 가는 길이 2인 경로가 두 개입니다. 첫 커밋 `87b09d2`를 지나는 길과 merge 커밋 `51dd8f5`를 지나는 길입니다. 최단 경로가 여러 개면 사전순으로 가장 작은 경로를 고르므로 `51dd8f5` 쪽이 출력됐습니다.

## 구현 설명 (과제 목표 5가지)

### 1. 커밋 그래프는 왜 DAG인가

커밋은 부모 커밋의 해시만 저장합니다(`Commit.parents`). 그래서 연결은 **자식 → 부모 한 방향**입니다.

사이클이 생기려면 어떤 커밋이 자기보다 나중에 생길 커밋을 부모로 가져야 합니다. 하지만 커밋을 만들 때 부모는 **이미 존재하는 커밋**이어야 하고, 만든 뒤에는 부모를 바꾸지 않습니다. 그래서 화살표는 항상 과거로만 향하고 제자리로 돌아올 수 없습니다.

**merge 커밋은 부모가 2개**라서 "부모는 하나"라는 트리 조건을 깨뜨립니다. 그래서 커밋 구조는 트리가 아니라 **방향성 비순환 그래프(DAG)** 입니다.

### 2. 부모가 먼저 나오는 로그: 위상 정렬

`log`는 **Kahn 알고리즘**(`topological_order`)을 씁니다.

1. 커밋마다 "아직 출력되지 않은 부모 수(진입 차수)"를 셉니다.
2. 그 수가 0인 커밋만 출력 후보가 됩니다.
3. 후보 하나를 출력하면 그 자식들의 수를 1씩 줄이고, 0이 된 자식을 후보에 넣습니다.

후보가 여럿이면 먼저 만든 커밋을 골라 출력 순서를 항상 같게 합니다.

시간순 정렬만으로는 부족합니다. 컴퓨터 시계가 틀리면 자식의 시간이 부모보다 이르게 찍힐 수 있기 때문입니다. 위상 정렬은 시간이 아니라 부모 관계만 보므로 항상 부모가 먼저 나옵니다.

### 3. 최단 경로와 조상 탐색: BFS

**최단 경로(`shortest_path`)**: 과제 정의대로 커밋-부모 연결을 양방향 간선으로 보고 BFS를 씁니다. 간선 길이가 모두 같으면 BFS에서 처음 도착한 거리가 최단 거리입니다.

최단 경로가 여러 개면 사전순으로 가장 작은 경로를 골라야 합니다. 이를 위해 **도착점에서** BFS를 돌려 모든 커밋의 "도착점까지 남은 거리"를 구합니다. 그다음 출발점부터, 남은 거리가 정확히 1 줄어드는 이웃 중 해시가 가장 작은 것을 고릅니다. 해시 길이가 모두 7자로 같으므로 매 단계 가장 작은 것을 고르면 전체 경로 문자열도 사전순으로 가장 작습니다.

**조상 탐색(`find_ancestors`)**: 부모 방향으로만 BFS를 합니다. merge가 있으면 같은 조상에 두 길로 도착하므로 방문 기록(`seen`)으로 중복을 막습니다.

두 탐색 모두 시간복잡도는 **O(V + E)** 입니다 (V: 커밋 수, E: 부모 연결 수).

### 4. 정렬 알고리즘

`log --sort-by`는 직접 구현한 **병합 정렬**을 씁니다. 비교 기준은 `key` 함수로 받아서 날짜와 작성자 정렬이 같은 함수를 공유합니다.

| 알고리즘 | 평균 | 최악 | 안정 정렬 |
|---|---|---|---|
| 병합 정렬 (`merge_sort`) | O(n log n) | O(n log n) | O |
| 퀵 정렬 (`quick_sort`) | O(n log n) | O(n²) | X |
| 삽입 정렬 (`insertion_sort`) | O(n²) | O(n²) | O |

**안정 정렬**은 값이 같은 원소의 원래 순서를 유지하는 정렬입니다. 병합 정렬은 합칠 때 오른쪽이 "확실히 작을 때만"(`<`) 오른쪽을 먼저 넣어서 안정성을 지킵니다. 그래서 `log --sort-by=author`에서 같은 작성자의 커밋은 만든 순서대로 나옵니다. 퀵 정렬은 분할 중 멀리 떨어진 원소끼리 자리를 바꾸므로 같은 값의 순서가 뒤집힐 수 있습니다.

### 5. 역색인이 빠른 이유

`commit`할 때 메시지를 공백으로 나누고 소문자로 정규화한 단어마다 커밋 해시를 등록합니다. 키워드 색인(`단어 → 해시 목록`)과 작성자 색인(`작성자 → 해시 목록`) 두 가지를 둡니다.

| 방식 | 검색 비용 |
|---|---|
| 순회 검색 | 커밋 N개의 메시지를 전부 확인. O(N × 메시지 길이) |
| 역색인 | 딕셔너리 조회 한 번 O(1) + 결과 k개 처리 O(k) |

대신 커밋할 때마다 색인을 갱신하는 비용과 추가 메모리가 듭니다. 검색은 저장보다 훨씬 자주 일어나므로 이득입니다.

정규화할 때 단어 양 끝의 문장부호도 떼어 냅니다(`Fix login.` → `login`). 여러 단어 검색은 단어별 목록의 **교집합**을 구합니다. 한쪽 목록을 집합으로 바꿔서 O(a + b)에 계산합니다.

## 보너스 과제

- **merge**: 현재 브랜치 HEAD와 대상 브랜치 HEAD를 부모로 하는 커밋을 만듭니다.
- **diff**: 최장 공통 부분 수열(LCS)을 동적 계획법으로 구해서, 공통 줄(공백), 삭제(`-`), 추가(`+`)를 구분해 출력합니다. 시간과 메모리 모두 O(n × m)입니다.
- **benchmark**: 같은 무작위 데이터로 정렬 3종의 실행 시간을 입력 크기별로 비교합니다. 데이터가 2배가 되면 O(n log n)은 약 2배, O(n²)은 약 4배 느려집니다.

```text
mini-git> benchmark 1000 2000 4000
size           merge       quick   insertion
1000          1.95ms      1.11ms     23.18ms
2000          4.00ms      2.40ms     91.82ms
4000          8.82ms      6.65ms    398.55ms
```
(실행 시간은 컴퓨터마다 다릅니다.)

## 제약 사항 준수

- 그래프 전용 라이브러리를 쓰지 않았습니다.
- 파이썬 표준 정렬 API를 쓰지 않고 정렬을 직접 구현했습니다.
- 커밋 해시는 sha1 앞 7자리로 만들고, 이미 있는 해시면 다시 만들어 세션 안에서 중복되지 않게 했습니다.
- 탐색, 정렬, 색인 로직은 독립된 함수와 클래스로 분리하고 docstring을 달았습니다.

## 한계

- 파일 내용은 추적하지 않고 커밋 메타데이터만 다룹니다 (과제 범위).
- 검색은 단어 단위 완전 일치입니다. `log`로 `login`을 찾지는 못합니다.
- 작성자 검색은 대소문자를 구분합니다.
