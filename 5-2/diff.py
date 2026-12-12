"""(보너스) 두 텍스트의 줄 단위 비교. LCS 동적 계획법.

다른 파일에 의존하지 않는 독립 모듈이다.
"""


def line_diff(a, b):
    """(보너스) LCS(최장 공통 부분 수열)로 두 줄 목록 a, b의 차이를 구한다.

    반환: [(표시, 줄), ...]  표시는 '  '(공통), '- '(a에만 있음 = 삭제), '+ '(b에만 있음 = 추가)
    dp[i][j] = a[i:]와 b[j:]의 공통 부분 수열 최대 길이. 표를 채우는 데 O(n*m).
    공통 줄을 최대한 많이 남기면, 나머지가 곧 '최소한의 추가/삭제'가 된다.
    """
    n, m = len(a), len(b)   # 표 만들기
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1): #뒤에서부터 채우기(오른쪽 칸 or 아래 칸 중 큰 값을 읽기 때문에)
        for j in range(m - 1, -1, -1):
            if a[i] == b[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1]) 

    result = [] # 표를 보며 결과 만들기
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            result.append(("  ", a[i]))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:  # a[i]를 버려도 공통 길이가 안 줄면 → 삭제
            result.append(("- ", a[i]))
            i += 1
        else:
            result.append(("+ ", b[j]))
            j += 1
    result += [("- ", x) for x in a[i:]]
    result += [("+ ", x) for x in b[j:]]
    return result
