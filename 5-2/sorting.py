"""정렬 알고리즘 직접 구현 (파이썬 표준 정렬 API는 쓰지 않는다) + 성능 비교.

세 함수 모두 key(item) 기준 오름차순으로 정렬한 "새 리스트"를 돌려준다.
다른 파일에 의존하지 않는 독립 모듈이다.
"""
import random
import time


def merge_sort(items, key):
    """병합 정렬. key(item) 값 기준 오름차순으로 정렬한 새 리스트를 반환한다.

    - 시간복잡도: 평균 O(n log n), 최악 O(n log n)
      (반으로 쪼개기 log n 단계 × 단계마다 n개 합치기)
    - 안정 정렬: key가 같으면 원래 순서를 유지한다 (아래 `<` 비교 덕분).
    """
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)

    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        # 오른쪽이 "확실히 작을 때만" 오른쪽을 먼저 넣는다 → 같으면 왼쪽(원래 앞쪽)이 먼저
        if key(right[j]) < key(left[i]):
            merged.append(right[j])
            j += 1
        else:
            merged.append(left[i])
            i += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def quick_sort(items, key):
    """퀵 정렬 (제자리 분할, Lomuto 방식). 정렬된 새 리스트를 반환한다.

    - 시간복잡도: 평균 O(n log n), 최악 O(n^2) (피벗이 매번 최솟값/최댓값일 때)
    - 불안정 정렬: 분할 중 원소를 멀리 떨어진 자리와 swap하므로
      key가 같은 원소들의 원래 순서가 뒤바뀔 수 있다.
    """
    arr = list(items)

    def sort(lo, hi):
        if lo >= hi: # lo : 시작 , hi : 끝
            return
        mid = (lo + hi) // 2
        arr[mid], arr[hi] = arr[hi], arr[mid]  # 가운데 값을 맨 끝으로 보내 피벗으로 사용 → 이미 정렬된 입력에서 최악 회피
        pivot = key(arr[hi])
        store = lo  # store 왼쪽은 전부 피벗보다 작은 값
        for i in range(lo, hi):
            if key(arr[i]) < pivot:
                arr[i], arr[store] = arr[store], arr[i] # 피벗 보다 작은 값들을 모두 store 자리로 보냄
                store += 1
        arr[store], arr[hi] = arr[hi], arr[store]  # 마지막 store 자리에 피벗을 보냄
        sort(lo, store - 1) # 처음 피벗값만 자리가 정해졌으니 그 전과 후도 정렬 필요하니 재귀
        sort(store + 1, hi)

    # ponytail: 같은 값이 아주 많으면 Lomuto는 O(n^2)+깊은 재귀, 그땐 3분할(Dutch flag)로 교체
    sort(0, len(arr) - 1)
    return arr


def insertion_sort(items, key):
    """삽입 정렬. 카드를 한 장씩 집어 이미 정렬된 앞쪽의 알맞은 자리에 끼워 넣는다.

    - 시간복잡도: 평균 O(n^2), 최악 O(n^2), 거의 정렬된 입력이면 O(n)
    - 안정 정렬: 자기보다 "확실히 큰" 값만 뒤로 밀어내므로 같은 key의 순서가 유지된다.
    """
    arr = list(items)
    for i in range(1, len(arr)):
        cur = arr[i]
        k = key(cur)
        j = i - 1 # 바로 왼쪽 칸 부터 비교
        while j >= 0 and k < key(arr[j]):
            arr[j + 1] = arr[j] # j+1자리에 j자리 넣고, 즉 오른쪽으로 1칸씩 밀기
            j -= 1
        arr[j + 1] = cur # j자리에 cur을 넣음
    return arr


SORTS = [("merge", merge_sort), ("quick", quick_sort), ("insertion", insertion_sort)]


def benchmark(sizes, seed=0):
    """(보너스) 같은 무작위 데이터로 정렬 3종의 실행 시간(ms)을 입력 크기별로 비교한 표를 반환한다.

    n이 2배가 될 때 O(n log n)은 약 2배, O(n^2)는 약 4배 느려지는 것을 눈으로 확인할 수 있다.
    """
    rng = random.Random(seed)  # seed 고정 → 실행할 때마다 같은 데이터
    lines = ["size".ljust(8) + "".join(name.rjust(12) for name, _ in SORTS)] # ljust(8): 왼쪽정렬, 8칸이 되게 오른쪽을 공백으로 채움
    for n in sizes:
        data = [rng.random() for _ in range(n)]
        row = str(n).ljust(8)
        for _, sort_fn in SORTS:
            start = time.perf_counter()
            sort_fn(data, key=lambda x: x)
            row += f"{(time.perf_counter() - start) * 1000:10.2f}ms"
        lines.append(row)
    return "\n".join(lines)
