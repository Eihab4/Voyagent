import logging
from typing import Protocol

from app.agents.errors import AgentRunFailedError
from app.agents.planner import PlanningProgress
from app.dtos.trip.destination_recommendation import DestinationRecommendation
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.plan_trip_response import PlanTripResponse
from app.dtos.trip.planned_destination import PlannedDestination
from app.dtos.trip.trip_plan import TripPlan

MIN_TRIP_NIGHTS = 1
MAX_TRIP_NIGHTS = 30

logger = logging.getLogger(__name__)


class InvalidTripDatesError(Exception):
    pass


class TripPlanningFailedError(Exception):
    pass


class TripPlanner(Protocol):
    def plan(self, request: PlanTripRequest, progress: PlanningProgress) -> TripPlan:
        """Raise AgentRunFailedError when the agents cannot produce a plan."""
        ...


class TripPlanningService:
    def __init__(self, trip_planner: TripPlanner) -> None:
        self._trip_planner = trip_planner

    def plan_trip(
        self, request: PlanTripRequest, progress: PlanningProgress
    ) -> PlanTripResponse:
        night_count = (request.end_date - request.start_date).days
        if not MIN_TRIP_NIGHTS <= night_count <= MAX_TRIP_NIGHTS:
            raise InvalidTripDatesError
        try:
            trip_plan = self._trip_planner.plan(request, progress)
        except AgentRunFailedError as error:
            logger.warning("trip_planning_failed")
            raise TripPlanningFailedError from error
        response = PlanTripResponse(
            recommendation=_recommend(trip_plan.recommendation, request, night_count),
            runner_ups=[
                _recommend(runner_up, request, night_count)
                for runner_up in trip_plan.runner_ups
            ],
        )
        logger.info(
            "trip_planned",
            extra={"is_within_budget": response.recommendation.is_within_budget},
        )
        return response


def _recommend(
    destination: PlannedDestination, request: PlanTripRequest, night_count: int
) -> DestinationRecommendation:
    total_cost = (
        destination.flight_cost + destination.hotel_cost + destination.food_cost
    )
    is_within_total_budget = total_cost <= request.total_budget
    is_within_hotel_budget = (
        destination.hotel_cost <= request.hotel_budget_per_night * night_count
    )
    return DestinationRecommendation(
        destination=destination,
        total_cost=total_cost,
        is_within_budget=is_within_total_budget and is_within_hotel_budget,
    )
