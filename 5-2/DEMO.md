# Mini Git 시연 명령어 모음

> 해시는 `개수:salt:사용자:메시지`로 만들어서 **아래 순서와 글자를 그대로** 입력하면 같은 해시가 나온다.
> (사용자 이름 `Alice`, 메시지, 순서 중 하나라도 바뀌면 해시도 바뀐다)

## 0. 준비

```powershell
python main.py --check     # self check OK 가 나와야 함
python main.py
```

diff 시연용 파일 (5-2 폴더에 `old.txt`, `new.txt`, .gitignore로 커밋 제외됨)

```
old.txt: A / B / C        new.txt: A / C / D
```

---

## 1. 시작 — init, status

```
log                         → Not initialized. Run: init <user_name>
init Alice
status                      → Current commit: None / No commits yet.
```

💬 init 전에는 저장소가 없어서 명령이 막힌다. (diff, benchmark만 예외)

## 2. 커밋과 브랜치 — commit, branch, switch

```
commit "Add login page"     → [main 545ad3f] Add login page
commit "Fix login bug"      → [main 5acab21] Fix login bug
branch feature              → Created branch: feature
switch feature
commit "Add search feature" → [feature 27f197c]
commit "Fix search typo"    → [feature 8cb9a39]
switch main
commit "Update README"      → [main cf7e23d]
```

💬 브랜치는 커밋 해시 하나를 가리키는 포스트잇. 새 브랜치는 **같은 커밋**을 가리키고, commit하면 **HEAD 브랜치만** 앞으로 움직인다.

## 3. merge — 부모가 2개인 커밋 (보너스)

```
merge feature               → [main ce9f76d] Merge branch 'feature' into main
status                      → Current commit: ce9f76d
```

💬 부모가 `cf7e23d`(main)와 `8cb9a39`(feature) 두 개 → 트리가 아니라 **DAG**가 된다.

지금 그래프:
```
545ad3f ← 5acab21 ← cf7e23d ←─ ce9f76d (main)
              ↖                 ↙
               27f197c ← 8cb9a39 (feature)
```

## 4. log — 위상 정렬

```
log
```
→ 545ad3f, 5acab21, 27f197c, 8cb9a39, cf7e23d, ce9f76d

💬 부모가 항상 자식보다 먼저 나온다 (Kahn 알고리즘). 후보가 여러 개면 **먼저 만든 것(seq)** 부터. 시간이 아니라 seq를 쓰는 이유: 시계는 틀릴 수 있다.

## 5. log 정렬 옵션 — 직접 구현한 병합 정렬

```
log --sort-by=author
log --sort-by=date
```

💬 sorted() 금지라 병합 정렬을 직접 구현. **안정 정렬**이라 작성자가 같으면 원래(생성) 순서가 유지된다.

## 6. path — BFS 최단 경로

```
path 545ad3f 8cb9a39        → Path: 545ad3f -> 5acab21 -> 27f197c -> 8cb9a39
path 27f197c cf7e23d        → Path: 27f197c -> 5acab21 -> cf7e23d
```

💬 두 번째가 핵심. `27f197c`와 `cf7e23d`는 형제라서 화살표 방향만 따라가면 못 간다. **방향을 없앤 그래프**를 따로 만들어 공통 조상 `5acab21`을 거쳐 간다.

## 7. ancestors — 조상 전부 찾기

```
ancestors ce9f76d           → Found 5 ancestor(s)  (merge 커밋이라 양쪽 다)
ancestors 545ad3f           → No ancestors.        (첫 커밋)
```

💬 BFS + `seen`으로 merge에서 두 갈래가 다시 만나는 `5acab21`을 한 번만 센다.

## 8. search — 역색인

```
search login                → 2개 (Add login page, Fix login bug)
search fix login            → 1개 (Fix login bug) ← 교집합
search --author=Alice       → 6개
search xyz                  → No commits found.
```

💬 단어 → 커밋 딕셔너리라 O(1). 저장/검색 모두 같은 정규화(소문자 + 문장부호 제거).

## 9. diff — LCS (보너스, init 없이도 됨)

```
diff old.txt new.txt
```
```
--- old.txt
+++ new.txt
  A
- B
  C
+ D
```

💬 공통 줄 A, C를 최대한 살리고(LCS, DP 표) 나머지만 `-`/`+`.

## 10. benchmark — 정렬 3종 비교 (init 없이도 됨)

```
benchmark
```

💬 크기가 2배가 되면 merge/quick은 약 2배, insertion은 약 **4배** → O(n log n) vs O(n²)가 숫자로 보인다.

## 11. 에러 처리

```
foo                         → Unknown command: foo
branch feature              → Branch already exists: feature
switch nope                 → Unknown branch: nope
path 545ad3f zzzzzzz        → Unknown commit: zzzzzzz
diff old.txt                → Invalid args
diff old.txt nope.txt       → Cannot read file: nope.txt
commit                      → Invalid args
exit
```

---

## ⚠️ 시연에서 피할 것

- **merge 두 번 하지 말 것.** feature가 이미 합쳐졌어도 `merge feature`를 다시 하면 merge 커밋이 또 생긴다.
  (`Nothing to merge.`는 두 브랜치가 **같은 커밋**일 때만 나온다. 진짜 Git은 "Already up to date.")
- 해시가 위와 다르면 `init Alice`부터 다시 (메시지 글자 하나까지 같아야 함).
