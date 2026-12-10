from collections.abc import Sequence
from datetime import date

import httpx2
import openai
import pytest
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatResult
from pydantic import ConfigDict, Field

from app.dtos.search.web_search_result import WebSearchResult
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.enums.trip import Currency, Interest

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"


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


class ScriptedChatModel(GenericFakeChatModel):
    received_messages: list[list[BaseMessage]] = Field(default_factory=list)

    def bind_tools(
        self,
        tools: Sequence[object],
        *,
        tool_choice: str | None = None,
        **kwargs: object,
    ) -> ScriptedChatModel:
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: object,
    ) -> ChatResult:
        self.received_messages.append(list(messages))
        return super()._generate(messages, stop=stop, run_manager=run_manager)


class FailingChatModel(ScriptedChatModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    failure: Exception

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: object,
    ) -> ChatResult:
        raise self.failure


def build_tool_call_message(tool_name: str, arguments: dict[str, object]) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": tool_name, "args": arguments, "id": f"call_{tool_name}"}],
    )


def build_openai_failures() -> list[Exception]:
    request = httpx2.Request("POST", OPENAI_CHAT_URL)
    return [
        openai.APITimeoutError(request=request),
        openai.APIConnectionError(request=request),
        openai.RateLimitError(
            "Rate limit reached",
            response=httpx2.Response(429, request=request),
            body=None,
        ),
    ]


OPENAI_FAILURE_IDS = ["timeout", "provider_down", "rate_limited"]


@pytest.fixture
def trip_request() -> PlanTripRequest:
    return PlanTripRequest(
        home_city="Lisbon",
        start_date=date(2027, 6, 1),
        end_date=date(2027, 6, 8),
        total_budget=2000,
        hotel_budget_per_night=120,
        currency=Currency.EUR,
        interests=[Interest.NATURE, Interest.SEA],
        max_flight_hours=4,
        max_time_zone_difference_hours=2,
        wants_restaurants_nearby=True,
    )
