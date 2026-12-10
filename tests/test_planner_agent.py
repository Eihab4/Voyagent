import pytest
from langchain_core.messages import AIMessage

from app.agents.errors import AgentRunFailedError
from app.agents.planner import PlannerAgent
from app.dtos.trip.destination_candidate import DestinationCandidate
from app.dtos.trip.destination_shortlist import DestinationShortlist
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.planned_destination import PlannedDestination
from app.dtos.trip.trip_plan import TripPlan
from tests.conftest import (
    OPENAI_FAILURE_IDS,
    FailingChatModel,
    FakeCostChecker,
    FakeDestinationFinder,
    FakePlanningProgress,
    ScriptedChatModel,
    build_openai_failures,
    build_tool_call_message,
)

SPLIT_PLAN: dict[str, object] = {
    "city": "Split",
    "country": "Croatia",
    "reason": "Clear sea, islands and Krka National Park, all inside your budget.",
    "flight_hours": 3.5,
    "time_zone_difference_hours": 1,
    "flight_cost": 240,
    "hotel_cost": 770,
    "food_cost": 350,
    "nearby_restaurants": ["Konoba Matejuska"],
}


def build_planner(
    scripted_answers: list[AIMessage],
    destination_finder: FakeDestinationFinder,
    cost_checker: FakeCostChecker,
) -> tuple[PlannerAgent, ScriptedChatModel]:
    chat_model = ScriptedChatModel(messages=iter(scripted_answers))
    return PlannerAgent(chat_model, destination_finder, cost_checker), chat_model


def ask_scout(excluded_destinations: list[str]) -> AIMessage:
    return build_tool_call_message(
        "find_destinations", {"excluded_destinations": excluded_destinations}
    )


def ask_cost_checker(destinations: list[str]) -> AIMessage:
    return build_tool_call_message("check_costs", {"destinations": destinations})


def answer_with_split() -> AIMessage:
    return build_tool_call_message(
        "TripPlan", {"recommendation": SPLIT_PLAN, "runner_ups": []}
    )


def test_plan_asks_scout_then_cost_checker_and_returns_the_plan(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    planner, _ = build_planner(
        [ask_scout([]), ask_cost_checker(["Split, Croatia"]), answer_with_split()],
        fake_destination_finder,
        fake_cost_checker,
    )

    trip_plan = planner.plan(trip_request, FakePlanningProgress())

    assert trip_plan == TripPlan(
        recommendation=PlannedDestination(
            city="Split",
            country="Croatia",
            reason="Clear sea, islands and Krka National Park, all inside your budget.",
            flight_hours=3.5,
            time_zone_difference_hours=1,
            flight_cost=240,
            hotel_cost=770,
            food_cost=350,
            nearby_restaurants=["Konoba Matejuska"],
        ),
        runner_ups=[],
    )
    assert fake_destination_finder.received_exclusions == [[]]
    assert fake_cost_checker.received_destinations == [["Split, Croatia"]]


def test_plan_reports_each_step_as_the_team_works(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
    fake_planning_progress: FakePlanningProgress,
) -> None:
    fake_destination_finder.shortlist = DestinationShortlist(
        candidates=[
            DestinationCandidate(
                city="Split",
                country="Croatia",
                why_it_matches="Sea and islands.",
                flight_hours=3.5,
                time_zone_difference_hours=1,
            )
        ]
    )
    planner, _ = build_planner(
        [ask_scout([]), ask_cost_checker(["Split, Croatia"]), answer_with_split()],
        fake_destination_finder,
        fake_cost_checker,
    )

    planner.plan(trip_request, fake_planning_progress)

    assert fake_planning_progress.reported_steps == [
        ("scouting", []),
        ("shortlist", ["Split, Croatia"]),
        ("pricing", ["Split, Croatia"]),
        ("choosing", []),
    ]


def test_plan_when_scout_fails_reports_no_shortlist(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
    fake_planning_progress: FakePlanningProgress,
) -> None:
    fake_destination_finder.failure = AgentRunFailedError()
    planner, _ = build_planner(
        [ask_scout([]), answer_with_split()], fake_destination_finder, fake_cost_checker
    )

    planner.plan(trip_request, fake_planning_progress)

    assert fake_planning_progress.reported_steps == [("scouting", [])]


def test_plan_sends_trip_details_to_the_model(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    planner, chat_model = build_planner(
        [answer_with_split()], fake_destination_finder, fake_cost_checker
    )

    planner.plan(trip_request, FakePlanningProgress())

    assert chat_model.received_messages[0][-1].content == (
        "Plan a trip for this traveller.\n"
        "Home city: Lisbon\n"
        "Travel dates: 2027-06-01 to 2027-06-08 (7 nights)\n"
        "Interests: nature, sea\n"
        "Total budget: 2000 EUR\n"
        "Hotel budget per night: 120 EUR\n"
        "Maximum flight time: 4 hours\n"
        "Maximum time-zone difference: 2 hours\n"
        "Wants restaurants nearby: yes"
    )


def test_plan_gives_the_scouts_shortlist_to_the_model(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    fake_destination_finder.shortlist = DestinationShortlist(
        candidates=[
            DestinationCandidate(
                city="Split",
                country="Croatia",
                why_it_matches="Sea and islands.",
                flight_hours=3.5,
                time_zone_difference_hours=1,
            )
        ]
    )
    planner, chat_model = build_planner(
        [ask_scout([]), answer_with_split()], fake_destination_finder, fake_cost_checker
    )

    planner.plan(trip_request, FakePlanningProgress())

    assert chat_model.received_messages[1][-1].content == (
        '{"candidates":[{"city":"Split","country":"Croatia",'
        '"why_it_matches":"Sea and islands.","flight_hours":3.5,'
        '"time_zone_difference_hours":1.0}]}'
    )


def test_plan_when_scout_fails_tells_the_model_and_still_plans(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    fake_destination_finder.failure = AgentRunFailedError()
    planner, chat_model = build_planner(
        [ask_scout([]), answer_with_split()], fake_destination_finder, fake_cost_checker
    )

    trip_plan = planner.plan(trip_request, FakePlanningProgress())

    assert chat_model.received_messages[1][-1].content == (
        "The Destination Scout could not finish. Plan with what you have."
    )
    assert trip_plan.recommendation.city == "Split"


def test_plan_when_cost_checker_fails_tells_the_model_and_still_plans(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    fake_cost_checker.failure = AgentRunFailedError()
    planner, chat_model = build_planner(
        [ask_cost_checker(["Split, Croatia"]), answer_with_split()],
        fake_destination_finder,
        fake_cost_checker,
    )

    trip_plan = planner.plan(trip_request, FakePlanningProgress())

    assert chat_model.received_messages[1][-1].content == (
        "The Cost Checker could not finish. Plan with what you have."
    )
    assert trip_plan.recommendation.city == "Split"


def test_plan_lets_the_scout_run_at_most_twice(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    planner, chat_model = build_planner(
        [
            ask_scout([]),
            ask_scout(["Split, Croatia"]),
            ask_scout(["Split, Croatia", "Nice, France"]),
            answer_with_split(),
        ],
        fake_destination_finder,
        fake_cost_checker,
    )

    planner.plan(trip_request, FakePlanningProgress())

    assert fake_destination_finder.received_exclusions == [[], ["Split, Croatia"]]
    assert chat_model.received_messages[3][-1].content == (
        "You already asked the Destination Scout twice. Plan with what you have."
    )


def test_plan_lets_the_cost_checker_run_at_most_twice(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
) -> None:
    planner, chat_model = build_planner(
        [
            ask_cost_checker(["Split, Croatia"]),
            ask_cost_checker(["Nice, France"]),
            ask_cost_checker(["Porto, Portugal"]),
            answer_with_split(),
        ],
        fake_destination_finder,
        fake_cost_checker,
    )

    planner.plan(trip_request, FakePlanningProgress())

    assert fake_cost_checker.received_destinations == [
        ["Split, Croatia"],
        ["Nice, France"],
    ]
    assert chat_model.received_messages[3][-1].content == (
        "You already asked the Cost Checker twice. Plan with what you have."
    )


@pytest.mark.parametrize("failure", build_openai_failures(), ids=OPENAI_FAILURE_IDS)
def test_plan_when_the_model_fails_raises(
    trip_request: PlanTripRequest,
    fake_destination_finder: FakeDestinationFinder,
    fake_cost_checker: FakeCostChecker,
    failure: Exception,
) -> None:
    chat_model = FailingChatModel(messages=iter([]), failure=failure)
    planner = PlannerAgent(chat_model, fake_destination_finder, fake_cost_checker)

    with pytest.raises(AgentRunFailedError):
        planner.plan(trip_request, FakePlanningProgress())
