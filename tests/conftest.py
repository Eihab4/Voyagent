import pytest

from app.dtos.search.web_search_result import WebSearchResult


class FakeTavilySearchClient:
    def __init__(self) -> None:
        self.raw_response: dict[str, object] = {"results": []}
        self.failure: Exception | None = None
        self.received_searches: list[tuple[str, int, float]] = []

    def search(
        self, query: str, *, max_results: int, timeout: float
    ) -> dict[str, object]:
        self.received_searches.append((query, max_results, timeout))
        if self.failure is not None:
            raise self.failure
        return self.raw_response


class FakeWebSearcher:
    def __init__(self) -> None:
        self.results: list[WebSearchResult] = []
        self.failure: Exception | None = None

    def search(self, query: str) -> list[WebSearchResult]:
        if self.failure is not None:
            raise self.failure
        return self.results


@pytest.fixture
def fake_tavily_client() -> FakeTavilySearchClient:
    return FakeTavilySearchClient()


@pytest.fixture
def fake_web_searcher() -> FakeWebSearcher:
    return FakeWebSearcher()
