import logging
from typing import Protocol

from pydantic import BaseModel, ValidationError
from requests import RequestException
from tavily.errors import (
    BadRequestError,
    ForbiddenError,
    InvalidAPIKeyError,
    MissingAPIKeyError,
    UsageLimitExceededError,
)
from tavily.errors import TimeoutError as TavilyTimeoutError

from app.dtos.search.web_search_result import WebSearchResult

SEARCH_TIMEOUT_SECONDS = 15.0
MAX_RESULTS = 5

_SEARCH_FAILURES: tuple[type[Exception], ...] = (
    BadRequestError,
    ForbiddenError,
    InvalidAPIKeyError,
    MissingAPIKeyError,
    UsageLimitExceededError,
    TavilyTimeoutError,
    RequestException,
    ValidationError,
)

logger = logging.getLogger(__name__)


class WebSearchFailedError(Exception):
    pass


class WebSearcher(Protocol):
    def search(self, query: str) -> list[WebSearchResult]:
        """Raise WebSearchFailedError when the provider fails, times out or returns a malformed response."""
        ...


class TavilySearchClient(Protocol):
    def search(
        self, query: str, *, max_results: int, timeout: float
    ) -> dict[str, object]: ...


class _TavilySearchResponse(BaseModel):
    results: list[WebSearchResult]


class TavilyWebSearcher:
    def __init__(self, client: TavilySearchClient) -> None:
        self._client = client

    def search(self, query: str) -> list[WebSearchResult]:
        try:
            raw_response = self._client.search(
                query, max_results=MAX_RESULTS, timeout=SEARCH_TIMEOUT_SECONDS
            )
            results = _TavilySearchResponse.model_validate(raw_response).results
        except _SEARCH_FAILURES as error:
            logger.warning("web_search_failed", extra={"failure": type(error).__name__})
            raise WebSearchFailedError from error
        logger.info("web_search_completed", extra={"result_count": len(results)})
        return results
