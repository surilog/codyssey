from datetime import datetime
from repository import Repository
from commit_graph import Commit
from cli import MiniGit

def broken_commit(self, message, extra_parent=None):
    parent = self.branches[self.head]
    parents = [parent]                       # ← if parent else [] 를 뺀 버전
    if extra_parent:
        parents.append(extra_parent)
    c = Commit(self._new_hash(message), message, self.user, datetime.now(),
               parents, self.head, len(self.commits))
    self.commits[c.hash] = c
    self.branches[self.head] = c.hash
    self.index.add(c)
    return c

Repository.commit = broken_commit            # 실행 중에만 교체 (파일은 그대로)
g = MiniGit()
for s in ["init Alice", "commit A", "commit B"]:
    print(g.execute(s))

