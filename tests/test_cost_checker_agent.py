import pytest

from app.agents.cost_checker import CostCheckerAgent
from app.agents.errors import AgentRunFailedError
from app.dtos.trip.cost_report import CostReport
from app.dtos.trip.destination_cost_estimate import DestinationCostEstimate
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

SPLIT_ESTIMATE: dict[str, object] = {
    "city": "Split",
    "country": "Croatia",
    "flight_cost": 240,
    "hotel_cost": 770,
    "food_cost": 350,
    "nearby_restaurants": ["Konoba Matejuska", "Bokeria"],
}


def test_check_costs_returns_the_cost_report(trip_request: PlanTripRequest) -> None:
    chat_model = ScriptedChatModel(
        messages=iter(
            [build_tool_call_message("CostReport", {"estimates": [SPLIT_ESTIMATE]})]
        )
    )
    cost_checker = CostCheckerAgent(
        chat_model, build_web_search_tool(FakeWebSearcher())
    )

    cost_report = cost_checker.check_costs(trip_request, ["Split, Croatia"])

    assert cost_report == CostReport(
        estimates=[
            DestinationCostEstimate(
                city="Split",
                country="Croatia",
                flight_cost=240,
                hotel_cost=770,
                food_cost=350,
                nearby_restaurants=["Konoba Matejuska", "Bokeria"],
            )
        ]
    )


def test_check_costs_sends_budget_dates_and_destinations_to_the_model(
    trip_request: PlanTripRequest,
) -> None:
    chat_model = ScriptedChatModel(
        messages=iter([build_tool_call_message("CostReport", {"estimates": []})])
    )
    cost_checker = CostCheckerAgent(
        chat_model, build_web_search_tool(FakeWebSearcher())
    )

    cost_checker.check_costs(trip_request, ["Split, Croatia", "Nice, France"])

    assert chat_model.received_messages[0][-1].content == (
        "Home city: Lisbon\n"
        "Travel dates: 2027-06-01 to 2027-06-08 (7 nights)\n"
        "Currency: EUR\n"
        "Total budget: 2000\n"
        "Hotel budget per night: 120\n"
        "Wants restaurants nearby: yes\n"
        "Destinations: Split, Croatia; Nice, France"
    )


@pytest.mark.parametrize("failure", build_openai_failures(), ids=OPENAI_FAILURE_IDS)
def test_check_costs_when_the_model_fails_raises(
    trip_request: PlanTripRequest, failure: Exception
) -> None:
    chat_model = FailingChatModel(messages=iter([]), failure=failure)
    cost_checker = CostCheckerAgent(
        chat_model, build_web_search_tool(FakeWebSearcher())
    )

    with pytest.raises(AgentRunFailedError):
        cost_checker.check_costs(trip_request, ["Split, Croatia"])
