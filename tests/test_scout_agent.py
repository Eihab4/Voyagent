import pytest
from langchain_core.messages import AIMessage

from app.agents.errors import AgentRunFailedError
from app.agents.scout import ScoutAgent
from app.dtos.trip.destination_candidate import DestinationCandidate
from app.dtos.trip.destination_shortlist import DestinationShortlist
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.tools.web_search import build_web_search_tool
from tests.conftest import (
    OPENAI_FAILURE_IDS,
    FailingChatModel,
    FakeWebSearcher,
    ScriptedChatModel,
    build_openai_failures,
    build_tool_call_message,
)

SPLIT_CANDIDATE: dict[str, object] = {
    "city": "Split",
    "country": "Croatia",
    "why_it_matches": "Sea, islands and national parks close by.",
    "flight_hours": 3.5,
    "time_zone_difference_hours": 1,
}


def build_scout(
    scripted_answers: list[AIMessage],
) -> tuple[ScoutAgent, ScriptedChatModel]:
    chat_model = ScriptedChatModel(messages=iter(scripted_answers))
    scout = ScoutAgent(chat_model, build_web_search_tool(FakeWebSearcher()))
    return scout, chat_model


def build_endless_searches(count: int) -> list[AIMessage]:
    return [
        build_tool_call_message("search_web", {"query": f"beach towns {attempt}"})
        for attempt in range(count)
    ]


def test_find_destinations_returns_the_scouts_shortlist(
    trip_request: PlanTripRequest,
) -> None:
    scout, _ = build_scout(
        [
            build_tool_call_message(
                "DestinationShortlist", {"candidates": [SPLIT_CANDIDATE]}
            )
        ]
    )

    shortlist = scout.find_destinations(trip_request, [])

    assert shortlist == DestinationShortlist(
        candidates=[
            DestinationCandidate(
                city="Split",
                country="Croatia",
                why_it_matches="Sea, islands and national parks close by.",
                flight_hours=3.5,
                time_zone_difference_hours=1,
            )
        ]
    )


@pytest.mark.parametrize(
    ("excluded_destinations", "expected_exclusion_line"),
    [
        ([], "Excluded destinations: none"),
        (
            ["Split, Croatia", "Nice, France"],
            "Excluded destinations: Split, Croatia; Nice, France",
        ),
    ],
    ids=["no_exclusions", "two_exclusions"],
)
def test_find_destinations_sends_trip_limits_and_exclusions_to_the_model(
    trip_request: PlanTripRequest,
    excluded_destinations: list[str],
    expected_exclusion_line: str,
) -> None:
    scout, chat_model = build_scout(
        [build_tool_call_message("DestinationShortlist", {"candidates": []})]
    )

    scout.find_destinations(trip_request, excluded_destinations)

    assert chat_model.received_messages[0][-1].content == (
        "Home city: Lisbon\n"
        "Travel dates: 2027-06-01 to 2027-06-08\n"
        "Interests: nature, sea\n"
        "Maximum flight time: 4 hours\n"
        "Maximum time-zone difference: 2 hours\n"
        f"{expected_exclusion_line}"
    )


def test_find_destinations_retries_after_a_malformed_answer(
    trip_request: PlanTripRequest,
) -> None:
    malformed_candidate = {**SPLIT_CANDIDATE, "flight_hours": 0}
    scout, _ = build_scout(
        [
            build_tool_call_message(
                "DestinationShortlist", {"candidates": [malformed_candidate]}
            ),
            build_tool_call_message(
                "DestinationShortlist", {"candidates": [SPLIT_CANDIDATE]}
            ),
        ]
    )

    shortlist = scout.find_destinations(trip_request, [])

    assert [candidate.city for candidate in shortlist.candidates] == ["Split"]


def test_find_destinations_without_a_final_answer_raises(
    trip_request: PlanTripRequest,
) -> None:
    endless_searches = build_endless_searches(6)
    scout, _ = build_scout(endless_searches)

    with pytest.raises(AgentRunFailedError):
        scout.find_destinations(trip_request, [])


@pytest.mark.parametrize("failure", build_openai_failures(), ids=OPENAI_FAILURE_IDS)
def test_find_destinations_when_the_model_fails_raises(
    trip_request: PlanTripRequest, failure: Exception
) -> None:
    chat_model = FailingChatModel(messages=iter([]), failure=failure)
    scout = ScoutAgent(chat_model, build_web_search_tool(FakeWebSearcher()))

    with pytest.raises(AgentRunFailedError):
        scout.find_destinations(trip_request, [])
