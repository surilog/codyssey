"""Mini Git - 커밋 그래프(DAG), 그래프 탐색, 정렬, 역색인을 직접 구현한 CLI 프로그램.

실행:        python main.py
자가 점검:   python main.py --check

파일 구성 (의존 방향: 위 -> 아래)
  main.py          엔트리 포인트: REPL 루프 + 자가 점검
  cli.py           MiniGit: 명령 파싱, 실행, 출력
  repository.py    Repository: 커밋 보관함, 브랜치, HEAD
  commit_graph.py  Commit + 위상 정렬, 최단 경로, 조상 탐색
  search_index.py  역색인 (SEARCH)
  sorting.py       병합/퀵/삽입 정렬 + 성능 비교
  diff.py          줄 단위 diff (보너스)
"""
import random
import sys

from cli import MiniGit
from commit_graph import find_ancestors, shortest_path, topological_order
from diff import line_diff
from sorting import SORTS, insertion_sort, merge_sort


def main():
    app = MiniGit()
    while True:
        try:
            line = input("mini-git> ")
        except EOFError:
            break
        if line.strip().lower() in ("exit", "quit"):
            break
        out = app.execute(line)
        if out:
            print(out)


def self_check():
    """핵심 알고리즘이 깨지면 실패하는 최소 점검. 실행: python main.py --check"""
    assert merge_sort([3, 1, 2, 1], key=lambda x: x) == [1, 1, 2, 3] # assert 조건 으로 조건이 참이면 지나감, 거짓이면 AssertionError로 멈춤
    pairs = [("b", 1), ("a", 2), ("b", 3)]
    assert merge_sort(pairs, key=lambda p: p[0]) == [("a", 2), ("b", 1), ("b", 3)]  # merge 안정성 검사
    assert insertion_sort(  pairs, key=lambda p: p[0]) == [("a", 2), ("b", 1), ("b", 3)] # insertion 안정성 검사
    rng = random.Random(1)
    data = [rng.randint(0, 50) for _ in range(200)]  # 중복 값 섞인 데이터
    for _, sort_fn in SORTS:
        result = sort_fn(data, key=lambda x: x)
        assert all(result[i] <= result[i + 1] for i in range(len(result) - 1)), sort_fn.__name__
    assert line_diff(["a", "b", "c"], ["a", "c", "d"]) == [("  ", "a"), ("- ", "b"), ("  ", "c"), ("+ ", "d")]

    g = MiniGit()
    g.execute('init "Alice"')
    a = g.repo.commit("Initial commit").hash
    g.execute("branch feature")
    g.execute("switch feature")
    b = g.repo.commit("Add login feature").hash
    g.execute("switch main")
    c = g.repo.commit("Add payment feature").hash
    m = g.repo.commit("Merge", extra_parent=b).hash

    order = [x.hash for x in topological_order(g.repo.commits)]
    for x in g.repo.commits.values():
        for p in x.parents:
            assert order.index(p) < order.index(x.hash)
    # b와 c 사이 최단 경로는 b-a-c, b-m-c 두 개 → 가운데 hash가 작은 쪽이 정답
    assert shortest_path(g.repo.commits, b, c) == [b, min(a, m), c]
    assert set(find_ancestors(g.repo.commits, m)) == {a, b, c}
    assert g.repo.index.search_keyword("LOGIN") == [b]
    assert g.execute("path a b").startswith("Unknown commit")
    assert g.execute("SWITCH nope") == "Unknown branch: nope"
    print("self check OK")


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        main()
