import pytest
from pydantic import HttpUrl, ValidationError

from app.dtos.search.web_search_result import WebSearchResult
from app.providers.tavily import WebSearchFailedError
from app.tools.web_search import build_web_search_tool
from tests.conftest import FakeWebSearcher


def test_search_web_returns_results_as_json(
    fake_web_searcher: FakeWebSearcher,
) -> None:
    fake_web_searcher.results = [
        WebSearchResult(
            url=HttpUrl("https://example.com/lisbon-hotels"),
            content="Ten hotels under 100 EUR a night.",
        )
    ]
    search_tool = build_web_search_tool(fake_web_searcher)

    tool_output = search_tool.invoke({"query": "hotels in Lisbon"})

    assert tool_output == (
        '[{"url":"https://example.com/lisbon-hotels",'
        '"content":"Ten hotels under 100 EUR a night."}]'
    )


def test_search_web_with_no_results_returns_empty_json_list(
    fake_web_searcher: FakeWebSearcher,
) -> None:
    search_tool = build_web_search_tool(fake_web_searcher)

    tool_output = search_tool.invoke({"query": "hotels on the moon"})

    assert tool_output == "[]"


def test_search_web_when_search_fails_returns_unavailable_message(
    fake_web_searcher: FakeWebSearcher,
) -> None:
    fake_web_searcher.failure = WebSearchFailedError()
    search_tool = build_web_search_tool(fake_web_searcher)

    tool_output = search_tool.invoke({"query": "hotels in Lisbon"})

    assert tool_output == "Web search is unavailable right now. Continue without it."


@pytest.mark.parametrize(
    "tool_input",
    [{}, {"query": None}, {"query": 42}],
    ids=["missing_query", "null_query", "non_string_query"],
)
def test_search_web_with_invalid_input_is_rejected(
    fake_web_searcher: FakeWebSearcher, tool_input: dict[str, object]
) -> None:
    search_tool = build_web_search_tool(fake_web_searcher)

    with pytest.raises(ValidationError):
        search_tool.invoke(tool_input)
