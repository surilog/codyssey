# 트러블슈팅

코드를 바꿔 보거나 에러가 났을 때 **원래 코드와 바꾼 코드를 직접 실행해서** 비교한 기록입니다. 파일 이름이 소스 파일 이름과 같습니다. `commit_graph.py`에서 막히면 `commit_graph.md`를 열면 됩니다.

| 문서 | 소스 파일 | 다루는 것 |
|---|---|---|
| [repository.md](repository.md) | `repository.py` | 첫 커밋의 부모가 `[None]`이 되면 생기는 `KeyError`와 추적 과정 |
| [commit_graph.md](commit_graph.md) | `commit_graph.py` | 조상 탐색, 양방향 지도, 최단 경로, 위상 정렬을 바꿔 본 실험 11개 |
| [search_index.md](search_index.md) | `search_index.py` | 집합과 리스트, 정규화를 한쪽만 할 때, 교집합의 순서 등 실험 8개 |
| [sorting.md](sorting.md) | `sorting.py` | `<`와 `<=`, 원본 복사, 피벗 포함 재귀, `cur` 보관, 벤치마크 실험 10개 |
| [diff.md](diff.md) | `diff.py` | `>=`와 `>`의 순서 차이, 남은 줄 처리, 표 크기와 `*` 복사 함정 등 실험 6개 |
| [cli.md](cli.md) | `cli.py` | 문지기 순서, 괄호 없는 함수, 안정 정렬이 필요한 이유, 참/거짓 판정 등 실험 7개 |

## 공통으로 배운 것

- **에러가 난 곳과 원인이 있는 곳은 다를 수 있다.** 트레이스백 맨 아래에서 시작해 그 값이 처음 만들어진 곳까지 거슬러 올라간다. ([repository.md](repository.md))
- **에러 없이 조용히 틀리는 게 더 위험하다.** 그래프 코드를 바꾼 실험은 대부분 에러가 나지 않았다. 작은 그래프로 결과를 직접 확인하고 `python main.py --check`를 돌리는 습관이 필요하다. ([commit_graph.md](commit_graph.md))
- **결과가 같아도 같은 코드가 아니다.** set과 list처럼 결과는 같은데 속도가 수백 배 차이 날 수 있다.

## 새 문서를 추가할 때

공부하면서 `search_index.py`, `sorting.py`, `diff.py`, `cli.py`에서 실험한 내용은 같은 폴더에 같은 이름(`search_index.md` 등)으로 추가하고, 위 표에 한 줄을 넣습니다.
