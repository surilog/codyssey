"""CLI 명령 처리: 한 줄을 파싱 -> 실행 -> 결과 문자열 반환 (print는 main.py에서만)."""
import shlex

from commit_graph import find_ancestors, shortest_path, topological_order
from diff import line_diff
from repository import Repository
from sorting import benchmark, merge_sort


def format_commit(c, show_branch=True): # 커밋 1개를 글자로
    stamp = c.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    tag = f" [{c.branch}]" if show_branch else ""
    return f"commit {c.hash} ({c.author}, {stamp}){tag}\n{c.message}"


def format_found(repo, hashes): # 검색 결과를 글자로
    if not hashes:
        return "No commits found."
    lines = [f"Found {len(hashes)} commit(s):"]
    lines += [f"- {h}: {repo.commits[h].message}" for h in hashes]
    return "\n".join(lines)


class MiniGit:
    """명령 한 줄을 파싱 → 실행 → 출력 문자열을 반환한다. (print는 main에서만)"""

    def __init__(self):
        self.repo = None
        self.handlers = {
            "branch": self.cmd_branch,
            "switch": self.cmd_switch,
            "commit": self.cmd_commit,
            "log": self.cmd_log,
            "path": self.cmd_path,
            "ancestors": self.cmd_ancestors,
            "search": self.cmd_search,
            "merge": self.cmd_merge,
            "diff": self.cmd_diff,
            "benchmark": self.cmd_benchmark,
            "status":self.cmd_status
        }
        self.no_repo_needed = {"diff", "benchmark"}  # 저장소와 상관없는 보너스 명령

    def cmd_status(self, args):
        if len(args) != 0:
            return "Invalid args"
        current_branch = self.repo.head
        current_commit_hash = self.repo.branches[current_branch]
        message = self.repo.commits[current_commit_hash].message if current_commit_hash else "No commits yet."      
        return f"Current branch: {current_branch}\nCurrent commit: {current_commit_hash}\nCurrent commit message: {message}\nCurrent user: {self.repo.user}"

    def execute(self, line):
        try:
            tokens = shlex.split(line)  # 따옴표로 감싼 "공백 포함 문자열"을 한 덩어리로
        except ValueError:              # 따옴표가 닫히지 않은 경우
            return "Invalid args"
        if not tokens:
            return ""
        cmd, args = tokens[0].lower(), tokens[1:]  # 명령어는 대소문자 구분 없음

        if cmd == "init":
            if not args:
                return "Invalid args"
            user = " ".join(args)
            self.repo = Repository(user)
            return f"Initialized repository.\nCurrent branch: main\nCurrent user: {user}"
        if cmd not in self.handlers:
            return f"Unknown command: {cmd}"
        if self.repo is None and cmd not in self.no_repo_needed:
            return "Not initialized. Run: init <user_name>"
        return self.handlers[cmd](args)

    def _check_commit(self, h):
        return None if h in self.repo.commits else f"Unknown commit: {h}"

    def cmd_branch(self, args):
        if len(args) != 1:
            return "Invalid args"
        name = args[0]
        if name in self.repo.branches:
            return f"Branch already exists: {name}"
        self.repo.branches[name] = self.repo.branches[self.repo.head]
        return f"Created branch: {name}"

    def cmd_switch(self, args):
        if len(args) != 1:
            return "Invalid args"
        if args[0] not in self.repo.branches:
            return f"Unknown branch: {args[0]}"
        self.repo.head = args[0]
        return f"Switched to branch: {args[0]}"

    def cmd_commit(self, args):
        message = " ".join(args).strip() # ============여기 질문 " " 띄어쓰기 이유

        if not message:
            return "Invalid args"
        c = self.repo.commit(message)
        return f"[{c.branch} {c.hash}] {c.message}"

    def cmd_log(self, args):
        if not self.repo.commits:
            return "No commits yet."
        if not args:
            return "\n".join(format_commit(c) for c in topological_order(self.repo.commits)) # 옵션 없으면 위상정렬도 보여줌

        keys = {
            "--sort-by=date": lambda c: c.timestamp,
            "--sort-by=author": lambda c: c.author,
        }
        if len(args) != 1 or args[0].lower() not in keys:
            return "Invalid args"
        # dict는 넣은 순서(=생성 순서)를 유지 → 안정 정렬이므로 동률이면 생성 순서대로
        ordered = merge_sort(list(self.repo.commits.values()), keys[args[0].lower()]) #==============여기도 질문(동작예시)
        return "\n".join(format_commit(c, show_branch=False) for c in ordered)

    def cmd_path(self, args):
        if len(args) != 2:
            return "Invalid args"
        for h in args:
            if err := self._check_commit(h):
                return err
        path = shortest_path(self.repo.commits, args[0], args[1])
        return "No path" if path is None else "Path: " + " -> ".join(path)

    def cmd_ancestors(self, args):
        if len(args) != 1:
            return "Invalid args"
        if err := self._check_commit(args[0]):
            return err
        found = find_ancestors(self.repo.commits, args[0])
        if not found:
            return "No ancestors."
        return format_found(self.repo, found).replace("commit(s)", "ancestor(s)") #format_found를 어떻게 재사용한다는거?

    def cmd_search(self, args):
        if not args:
            return "Invalid args"
        if args[0].lower().startswith("--author="):
            name = args[0][len("--author="):]
            if not name or len(args) != 1:
                return "Invalid args"
            return format_found(self.repo, self.repo.index.search_author(name))
        return format_found(self.repo, self.repo.index.search_keyword(" ".join(args)))#format_found를 어떻게 재사용한다는거?
#예시 필요

    def cmd_merge(self, args):
        """(보너스) 현재 브랜치 HEAD와 대상 브랜치 HEAD를 부모로 하는 merge 커밋을 만든다."""
        if len(args) != 1:
            return "Invalid args"
        target = args[0]
        if target not in self.repo.branches:
            return f"Unknown branch: {target}"
        theirs = self.repo.branches[target]
        if theirs is None or theirs == self.repo.branches[self.repo.head]:
            return "Nothing to merge."
        c = self.repo.commit(f"Merge branch '{target}' into {self.repo.head}", extra_parent=theirs) #코드 설명 필요
        return f"[{c.branch} {c.hash}] {c.message}"

    def cmd_diff(self, args):
        """(보너스) diff <file1> <file2> : 두 텍스트 파일을 줄 단위로 비교한다."""
        if len(args) != 2:
            return "Invalid args"
        contents = []
        for path in args:
            try:
                with open(path, encoding="utf-8-sig") as f:  # -sig: 메모장/PowerShell이 붙이는 BOM 제거
                    contents.append(f.read().splitlines())
            except (OSError, UnicodeDecodeError):
                return f"Cannot read file: {path}"
        lines = [f"--- {args[0]}", f"+++ {args[1]}"]
        lines += [mark + line for mark, line in line_diff(contents[0], contents[1])] # 동작이 어떻게 되는지 필요
        return "\n".join(lines)

    def cmd_benchmark(self, args):
        """(보너스) benchmark [크기 ...] : 정렬 알고리즘 실행 시간 비교. 기본 크기 100 500 1000 2000."""
        if not all(a.isdigit() and int(a) > 0 for a in args):
            return "Invalid args"
        sizes = [int(a) for a in args] or [100, 500, 1000, 2000]
        return benchmark(sizes)
