"""역색인(Inverted Index): 단어/작성자 -> 커밋 hash 목록.

다른 파일에 의존하지 않는 독립 모듈이다.
"""
import string


def normalize(word):
    """소문자로 바꾸고 양 끝의 문장부호를 뗀다. 예: "Login." -> "login"."""
    return word.lower().strip(string.punctuation)


class InvertedIndex:
    """역색인: 단어(또는 작성자) → 그 단어를 가진 커밋 hash 목록.

    순회 검색은 커밋 N개의 메시지를 전부 확인해야 해서 O(N × 메시지 길이)지만,
    역색인은 커밋할 때 미리 색인을 만들어 두므로 검색이 dict 조회 한 번(평균 O(1)) +
    결과 k개 출력(O(k))으로 끝난다.
    """

    def __init__(self):
        self.by_keyword = {} # 그 단어를 가진 커밋 해시 목록
        self.by_author = {} # 그 작성자의 커밋 해시 목록

    def add(self, commit):
        """커밋 메시지를 공백으로 쪼개고 소문자로 바꾼 단어마다 hash를 등록한다."""
        words = {normalize(word) for word in commit.message.split()}  # 집합 컴프리헨션 같은 단어 두 번 등록 방지
        words.discard("")
        for word in words:
            self.by_keyword.setdefault(word, []).append(commit.hash)
        self.by_author.setdefault(commit.author, []).append(commit.hash)

    def search_keyword(self, word):
        words = {normalize(w) for w in word.split()}
        words = [w for w in words if w]  # 공백만 있는 단어 제거
        if not words:
            return []
        result = self.by_keyword.get(words[0],[])
        for w in words[1:]:
            keep = set(self.by_keyword.get(w, [])) # keep : 이번 단어의 목록을 set으로 변경(O(1))
            result = [h for h in result if h in keep]
        return result

    def search_author(self, name):
        return self.by_author.get(name, [])
