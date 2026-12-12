"""커밋 그래프(DAG): 커밋 노드와 그래프 알고리즘.

- Commit            : 그래프의 "점". parents가 부모로 향하는 "화살표".
- topological_order : 부모가 항상 먼저 나오는 순서 (LOG)
- shortest_path     : 무방향 최단 경로, 동률이면 사전순 최소 (PATH)
- find_ancestors    : 부모 방향으로 도달 가능한 모든 조상 (ANCESTORS)

다른 파일에 의존하지 않는 독립 모듈이다.
"""
from collections import deque
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Commit:
    """커밋 하나. parents에 부모 커밋 hash를 담아 그래프의 간선(화살표)을 표현한다.

    자식 → 부모 방향으로만 화살표가 있고, 부모는 항상 자식보다 먼저 만들어지므로
    화살표를 따라가다 제자리로 돌아오는 일(사이클)이 생길 수 없다. 그래서 DAG다.
    """
    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: list   # 부모 hash 목록 (첫 커밋은 0개, 일반 커밋 1개, merge 커밋 2개)
    branch: str     # 커밋을 만들 때 있던 브랜치 이름 (출력용)
    seq: int        # 생성 순서 번호 (같은 시각 커밋의 순서를 정하기 위해)


def topological_order(commits):
    """Kahn 알고리즘(위상 정렬)으로 '부모가 항상 자식보다 먼저' 나오는 커밋 순서를 만든다.
    부모를 전부 출력한 커밋만 출력할 수 있다
    1. 각 커밋마다 '아직 출력 안 된 부모 수'를 센다.
    2. 그 수가 0인 커밋(= 부모가 모두 출력됨)만 출력 후보(ready)가 된다.
    3. 후보 하나를 출력하면, 그 자식들의 '남은 부모 수'를 1씩 줄인다.
    후보가 여럿이면 먼저 만들어진 커밋(seq가 작은 것)을 고른다.
    """
    remaining = {h: len(c.parents) for h, c in commits.items()} # 커밋 마다 남은 부모 수(진입 차수)
    children = {h: [] for h in commits} # children 은 이 커밋의 남은 자식, / 이때 모든 커밋에 빈 칸 먼저 둠
    # 부모 => 자식으로 뒤집기
    for h, c in commits.items():
        for p in c.parents:
            children[p].append(h) # p의 자식은 h

    ready = [h for h, n in remaining.items() if n == 0] # 남은 부모가 0인 커밋은 첫 후보
    order = []
    while ready:
        best = ready[0] # 후보 중 먼저 만든 것 선택
        for h in ready:
            if commits[h].seq < commits[best].seq: # 더 먼저 만든게 있으면 교체
                best = h
        ready.remove(best)
        order.append(commits[best]) #Log에 추가
        for child in children[best]: #방금 출력한 커밋의 자식들에게 남은 부모  -1,0이되면 후보로
            remaining[child] -= 1
            if remaining[child] == 0:
                ready.append(child)
    return order


def build_undirected(commits):
    """커밋-부모 연결을 양방향 간선으로 보는 인접 리스트 {hash: {이웃 hash, ...}}를 만든다."""
    adj = {h: set() for h in commits} # 모든 커밋에 빈 set을 만들어서 인접 리스트 초기화 ex) {a: set(), b: set(), c: set()}
    for h, c in commits.items(): # h: 커밋 hash, c: Commit 객체
        for p in c.parents: # 부모 hash를 하나씩 꺼내서 양방향 간선으로 연결 (첫 커밋은 부모가 없으므로 이 for문은 실행되지 않음 merge 커밋은 부모가 2개이므로 2번 실행됨)
            adj[h].add(p)# 연결 하나를 양방향으로 추가
            adj[p].add(h) # 부모도 자식을 암
    return adj


def bfs_distances(adj, start):
    """BFS로 start에서 각 노드까지의 최소 간선 수를 구한다. 도달 못 하는 노드는 결과에 없다."""
    dist = {start: 0} # 거리표 , 출발점은 거리가 0 / 각 커밋까지의 거리를 기록 / 방문기록(이미 방문함)의 역할도 함
    queue = deque([start]) # 큐에 출발점 넣고 시작
    while queue:
        cur = queue.popleft() # 줄에서 맨 앞을 꺼내서 현재 노드로 설정
        for nxt in adj[cur]: # 현재 노드의 이웃 노드들을 하나씩 꺼내서
            if nxt not in dist: # 아직 방문하지 않은 노드이면
                dist[nxt] = dist[cur] + 1 # 현재 노드까지의 거리 + 1을 기록
                queue.append(nxt) # 큐에 넣어서 나중에 방문하도록 함
    return dist


def shortest_path(commits, start, end):
    """무방향 그래프에서 start→end 최단 경로(hash 리스트)를 반환한다. 없으면 None.

    최단 경로가 여러 개면 'a->b->c' 문자열 사전순이 가장 작은 경로를 고른다.
      1) end에서 BFS를 돌려 모든 노드의 'end까지 남은 거리'를 구한다.
      2) start부터, 남은 거리가 정확히 1 줄어드는 이웃 중 hash가 가장 작은 것을 고른다.
    hash 길이가 모두 같으므로 매 단계 가장 작은 것을 고르면 전체 문자열도 사전순 최소다.
    """
    adj = build_undirected(commits) # 양방향 지도 만들기 , path는 화살표를 무시하니 adj가 필요
    dist = bfs_distances(adj, end) # 각 커밋에서 도착점까지 남은 거리 , end에서 BFS를 돌려서 각 커밋까지의 최단 거리를 구함
    if start not in dist: # 도달 못 하면 None 반환
        return None
    path = [start] # 경로는 출발점부터
    cur = start
    while cur != end:
        cur = min(n for n in adj[cur] if dist.get(n) == dist[cur] - 1) # 지금 커밋의 이웃 중에서 남은 거리가 정확히 1줄어드는 것 중 해시가 가장 작은 것
        path.append(cur)
    return path


def find_ancestors(commits, start):
    """부모 방향으로만 BFS를 해서 start에서 도달 가능한 모든 조상 hash를 반환한다.

    merge 커밋 때문에 같은 조상에 두 길로 도착할 수 있으므로 seen으로 중복을 막는다.
    """
    seen = set() 
    order = []
    queue = deque(commits[start].parents) # 조상을 찾으려면 부모 방향으로만 가야 하므로 start의 부모들을 큐에 넣고 시작(.parents)
    while queue:
        h = queue.popleft() # list.pop(0)도 맨 앞을 꺼내지만 , 뒤의 요소들을 한 칸씩 앞으로 옮겨야 하므로 O(n) 걸림. deque.popleft()는 O(1)
        if h in seen:
            continue
        seen.add(h) # 이미 방문한 조상 hash를 기록(O(1) 조회)
        order.append(h) # 조상 hash를 순서대로 기록
        queue.extend(commits[h].parents)
    return order
