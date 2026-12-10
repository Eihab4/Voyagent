import logging
from datetime import date

import pytest

from app.agents.errors import AgentRunFailedError
from app.dtos.trip.destination_recommendation import DestinationRecommendation
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.plan_trip_response import PlanTripResponse
from app.dtos.trip.planned_destination import PlannedDestination
from app.dtos.trip.trip_plan import TripPlan
from app.services.trip_planning_service import (
    InvalidTripDatesError,
    TripPlanningFailedError,
    TripPlanningService,
)
from tests.conftest import FakePlanningProgress, FakeTripPlanner


def build_planned_destination(
    city: str = "Split",
    flight_cost: int = 240,
    hotel_cost: int = 770,
    food_cost: int = 350,
) -> PlannedDestination:
    return PlannedDestination(
        city=city,
        country="Croatia",
        reason="Sea and islands.",
        flight_hours=3.5,
        time_zone_difference_hours=1,
        flight_cost=flight_cost,
        hotel_cost=hotel_cost,
        food_cost=food_cost,
        nearby_restaurants=[],
    )


def test_plan_trip_adds_total_cost_and_budget_check_to_every_destination(
    trip_request: PlanTripRequest,
) -> None:
    split = build_planned_destination()
    hvar = build_planned_destination(
        city="Hvar", flight_cost=300, hotel_cost=1400, food_cost=500
    )
    service = TripPlanningService(
        FakeTripPlanner(TripPlan(recommendation=split, runner_ups=[hvar]))
    )

    response = service.plan_trip(trip_request, FakePlanningProgress())

    assert response == PlanTripResponse(
        recommendation=DestinationRecommendation(
            destination=split, total_cost=1360, is_within_budget=True
        ),
        runner_ups=[
            DestinationRecommendation(
                destination=hvar, total_cost=2200, is_within_budget=False
            )
        ],
    )


@pytest.mark.parametrize(
    ("flight_cost", "hotel_cost", "food_cost", "is_within_budget"),
    [
        (240, 770, 350, True),
        (500, 840, 660, True),
        (501, 840, 660, False),
        (100, 841, 100, False),
        (1000, 1000, 1000, False),
    ],
    ids=[
        "under_both_budgets",
        "exactly_at_both_budgets",
        "total_one_over",
        "hotel_one_over_total_under",
        "over_both_budgets",
    ],
)
def test_plan_trip_checks_total_and_hotel_budget(
    trip_request: PlanTripRequest,
    flight_cost: int,
    hotel_cost: int,
    food_cost: int,
    is_within_budget: bool,
) -> None:
    destination = build_planned_destination(
        flight_cost=flight_cost, hotel_cost=hotel_cost, food_cost=food_cost
    )
    service = TripPlanningService(
        FakeTripPlanner(TripPlan(recommendation=destination, runner_ups=[]))
    )

    response = service.plan_trip(trip_request, FakePlanningProgress())

    assert response.recommendation.is_within_budget is is_within_budget


@pytest.mark.parametrize(
    "end_date",
    [date(2027, 6, 1), date(2027, 5, 31), date(2027, 7, 2)],
    ids=["same_day", "end_before_start", "thirty_one_nights"],
)
def test_plan_trip_with_invalid_dates_raises_without_planning(
    trip_request: PlanTripRequest, end_date: date
) -> None:
    fake_trip_planner = FakeTripPlanner(
        TripPlan(recommendation=build_planned_destination(), runner_ups=[])
    )
    service = TripPlanningService(fake_trip_planner)

    with pytest.raises(InvalidTripDatesError):
        service.plan_trip(
            trip_request.model_copy(update={"end_date": end_date}),
            FakePlanningProgress(),
        )

    assert fake_trip_planner.received_requests == []


@pytest.mark.parametrize(
    "end_date",
    [date(2027, 6, 2), date(2027, 7, 1)],
    ids=["one_night", "thirty_nights"],
)
def test_plan_trip_accepts_trip_length_boundaries(
    trip_request: PlanTripRequest, end_date: date
) -> None:
    request = trip_request.model_copy(update={"end_date": end_date})
    fake_trip_planner = FakeTripPlanner(
        TripPlan(recommendation=build_planned_destination(), runner_ups=[])
    )
    service = TripPlanningService(fake_trip_planner)

    service.plan_trip(request, FakePlanningProgress())

    assert fake_trip_planner.received_requests == [request]


def test_plan_trip_when_agents_fail_raises_and_logs_without_trip_details(
    trip_request: PlanTripRequest, caplog: pytest.LogCaptureFixture
) -> None:
    fake_trip_planner = FakeTripPlanner(
        TripPlan(recommendation=build_planned_destination(), runner_ups=[])
    )
    fake_trip_planner.failure = AgentRunFailedError()
    service = TripPlanningService(fake_trip_planner)

    with caplog.at_level(logging.INFO), pytest.raises(TripPlanningFailedError):
        service.plan_trip(trip_request, FakePlanningProgress())

    assert caplog.record_tuples == [
        ("app.services.trip_planning_service", logging.WARNING, "trip_planning_failed")
    ]
    assert "Lisbon" not in str(caplog.records[0].__dict__)


def test_plan_trip_logs_whether_the_recommendation_is_within_budget(
    trip_request: PlanTripRequest, caplog: pytest.LogCaptureFixture
) -> None:
    service = TripPlanningService(
        FakeTripPlanner(
            TripPlan(recommendation=build_planned_destination(), runner_ups=[])
        )
    )

    with caplog.at_level(logging.INFO, logger="app.services.trip_planning_service"):
        service.plan_trip(trip_request, FakePlanningProgress())

    assert caplog.record_tuples == [
        ("app.services.trip_planning_service", logging.INFO, "trip_planned")
    ]
    assert caplog.records[0].__dict__["is_within_budget"] is True
