import logging

import pytest
import requests
from pydantic import HttpUrl
from tavily.errors import InvalidAPIKeyError, UsageLimitExceededError
from tavily.errors import TimeoutError as TavilyTimeoutError

from app.dtos.search.web_search_result import WebSearchResult
from app.providers.tavily import TavilyWebSearcher, WebSearchFailedError
from tests.conftest import FakeTavilySearchClient


def test_search_returns_url_and_content_of_each_result(
    fake_tavily_client: FakeTavilySearchClient,
) -> None:
    fake_tavily_client.raw_response = {
        "query": "hotels in Lisbon",
        "results": [
            {
                "title": "Lisbon hotels",
                "url": "https://example.com/lisbon-hotels",
                "content": "Ten hotels under 100 EUR a night.",
                "score": 0.91,
            },
            {
                "title": "Alfama guide",
                "url": "https://example.org/alfama",
                "content": "Where to stay in Alfama.",
                "score": 0.42,
            },
        ],
    }
    searcher = TavilyWebSearcher(fake_tavily_client)

    results = searcher.search("hotels in Lisbon")

    assert results == [
        WebSearchResult(
            url=HttpUrl("https://example.com/lisbon-hotels"),
            content="Ten hotels under 100 EUR a night.",
        ),
        WebSearchResult(
            url=HttpUrl("https://example.org/alfama"),
            content="Where to stay in Alfama.",
        ),
    ]


def test_successful_search_logs_completed_event_with_result_count(
    fake_tavily_client: FakeTavilySearchClient, caplog: pytest.LogCaptureFixture
) -> None:
    fake_tavily_client.raw_response = {
        "results": [
            {"url": "https://example.com/lisbon-hotels", "content": "Ten hotels."},
            {"url": "https://example.org/alfama", "content": "Alfama guide."},
        ]
    }
    searcher = TavilyWebSearcher(fake_tavily_client)

    with caplog.at_level(logging.INFO):
        searcher.search("hotels near jane.doe@example.com")

    assert caplog.record_tuples == [
        ("app.providers.tavily", logging.INFO, "web_search_completed")
    ]
    assert caplog.records[0].__dict__["result_count"] == 2
    assert "jane.doe@example.com" not in str(caplog.records[0].__dict__)


def test_search_with_no_results_returns_empty_list(
    fake_tavily_client: FakeTavilySearchClient,
) -> None:
    fake_tavily_client.raw_response = {"results": []}
    searcher = TavilyWebSearcher(fake_tavily_client)

    results = searcher.search("hotels on the moon")

    assert results == []


def test_search_sends_query_with_result_limit_and_timeout(
    fake_tavily_client: FakeTavilySearchClient,
) -> None:
    searcher = TavilyWebSearcher(fake_tavily_client)

    searcher.search("hotels in Lisbon")

    assert fake_tavily_client.received_searches == [("hotels in Lisbon", 5, 15.0)]


@pytest.mark.parametrize(
    "failure",
    [
        TavilyTimeoutError(15.0),
        requests.ConnectionError("connection refused"),
        requests.HTTPError("502 Bad Gateway"),
        InvalidAPIKeyError("invalid key"),
        UsageLimitExceededError("limit reached"),
    ],
    ids=["timeout", "provider_down", "server_error", "invalid_api_key", "usage_limit"],
)
def test_search_when_provider_fails_raises_web_search_failed_error(
    fake_tavily_client: FakeTavilySearchClient, failure: Exception
) -> None:
    fake_tavily_client.failure = failure
    searcher = TavilyWebSearcher(fake_tavily_client)

    with pytest.raises(WebSearchFailedError):
        searcher.search("hotels in Lisbon")


@pytest.mark.parametrize(
    "raw_response",
    [
        {},
        {"results": None},
        {"results": [{"content": "No url."}]},
        {"results": [{"url": "https://example.com/page"}]},
        {"results": [{"url": "not a url", "content": "Bad url."}]},
        {"results": [{"url": "https://example.com/page", "content": None}]},
    ],
    ids=[
        "missing_results",
        "null_results",
        "missing_url",
        "missing_content",
        "invalid_url",
        "null_content",
    ],
)
def test_search_with_malformed_response_raises_web_search_failed_error(
    fake_tavily_client: FakeTavilySearchClient, raw_response: dict[str, object]
) -> None:
    fake_tavily_client.raw_response = raw_response
    searcher = TavilyWebSearcher(fake_tavily_client)

    with pytest.raises(WebSearchFailedError):
        searcher.search("hotels in Lisbon")


def test_failed_search_logs_event_without_query(
    fake_tavily_client: FakeTavilySearchClient, caplog: pytest.LogCaptureFixture
) -> None:
    fake_tavily_client.failure = TavilyTimeoutError(15.0)
    searcher = TavilyWebSearcher(fake_tavily_client)

    with caplog.at_level(logging.WARNING), pytest.raises(WebSearchFailedError):
        searcher.search("hotels near jane.doe@example.com")

    assert caplog.record_tuples == [
        ("app.providers.tavily", logging.WARNING, "web_search_failed")
    ]
    assert "jane.doe@example.com" not in str(caplog.records[0].__dict__)
