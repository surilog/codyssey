"""저장소: 커밋 보관함(hash -> Commit) + 브랜치 + HEAD + 역색인."""
import hashlib
from datetime import datetime

from commit_graph import Commit
from search_index import InvertedIndex


class Repository:
    """커밋 보관함(hash → Commit 해시맵) + 브랜치(이름 → 커밋 hash) + HEAD(현재 브랜치 이름)."""

    def __init__(self, user):
        self.user = user
        self.commits = {}              # hash로 O(1) 조회
        self.branches = {"main": None}  # 브랜치는 '커밋을 가리키는 이름표'일 뿐
        self.head = "main"
        self.index = InvertedIndex()

    def _new_hash(self, message):
        """sha1 앞 7자리로 hash를 만든다. 이미 있으면 salt를 바꿔 다시 만들어 중복을 막는다."""
        salt = 0
        while True:
            raw = f"{len(self.commits)}:{salt}:{self.user}:{message}" # : 로 이어붙임 ex) "Initial commit" -> "0:0:Alice:Initial commit"
            h = hashlib.sha1(raw.encode()).hexdigest()[:7] # sha1 해시값을 16진수로 변환 후 앞 7자리만 사용
            if h not in self.commits:
                return h
            salt += 1 # 중복이 있으면 salt를 바꿔서 다시 해시를 생성

    def commit(self, message, extra_parent=None): # extra_parent: merge 커밋일 때 부모가 2개이므로 추가 부모를 받음 , 보통 커밋에서는 안넘기니 None
        """HEAD 브랜치가 가리키던 커밋을 부모로 새 커밋을 만들고 브랜치를 앞으로 옮긴다."""
        parent = self.branches[self.head] # 현재 브랜치가 가리키는 커밋 hash, 즉 내가 서 있는 커밋
        parents = [parent] if parent else [] # 부모 목록을 만듬 ,이 줄이 없으면 첫 커밋의 부모가 [None]이 됨.그러면 조상 탐색에서 commits[None]을 꺼내다 KeyError발생
        if extra_parent: # merge 커밋이면 부모가 2개이므로 extra_parent를 추가 ==> 이를 통해서 커밋 그래프가 DAG 구조를 가지게 됨
            parents.append(extra_parent)
        c = Commit(self._new_hash(message), message, self.user, datetime.now(),
                   parents, self.head, len(self.commits)) # len(self.commits) : 생성 순서 번호(seq)를 위해 현재 커밋 수를 사용, 위상정렬에서 seq가 작은 커밋이 먼저 출력되도록 하기 위함
        self.commits[c.hash] = c
        self.branches[self.head] = c.hash # 지금 브랜치의 이름표만 앞으로 옮김, 즉 브랜치가 가리키는 커밋을 새로 만든 커밋으로 변경
        self.index.add(c) # 역색인에 등록, 검색을 위해 커밋 메시지와 작성자를 색인
        return c
