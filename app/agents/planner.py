from typing import Protocol

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool, StructuredTool, ToolException

from app.agents.errors import AgentRunFailedError
from app.agents.prompts import (
    CHECK_COSTS_TOOL_DESCRIPTION,
    COST_CHECKER_LIMIT_REACHED_MESSAGE,
    COST_CHECKER_UNAVAILABLE_MESSAGE,
    FIND_DESTINATIONS_TOOL_DESCRIPTION,
    PLANNER_SYSTEM_PROMPT,
    PLANNER_TASK_TEMPLATE,
    SCOUT_LIMIT_REACHED_MESSAGE,
    SCOUT_UNAVAILABLE_MESSAGE,
)
from app.agents.structured_run import run_for_structured_output
from app.dtos.trip.cost_report import CostReport
from app.dtos.trip.destination_shortlist import DestinationShortlist
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.trip_plan import TripPlan

PLANNER_AGENT_NAME = "trip_planner"
PLANNER_MODEL_CALL_LIMIT = 8
FIND_DESTINATIONS_TOOL_NAME = "find_destinations"
CHECK_COSTS_TOOL_NAME = "check_costs"
SUB_AGENT_CALL_LIMIT = 2


class DestinationFinder(Protocol):
    def find_destinations(
        self, request: PlanTripRequest, excluded_destinations: list[str]
    ) -> DestinationShortlist:
        """Raise AgentRunFailedError when no shortlist can be produced."""
        ...


class CostChecker(Protocol):
    def check_costs(
        self, request: PlanTripRequest, destinations: list[str]
    ) -> CostReport:
        """Raise AgentRunFailedError when no cost report can be produced."""
        ...


class PlanningProgress(Protocol):
    def report_scouting(self) -> None: ...

    def report_shortlist(self, destinations: list[str]) -> None: ...

    def report_pricing(self, destinations: list[str]) -> None: ...

    def report_choosing(self) -> None: ...


class PlannerAgent:
    def __init__(
        self,
        chat_model: BaseChatModel,
        destination_finder: DestinationFinder,
        cost_checker: CostChecker,
    ) -> None:
        self._chat_model = chat_model
        self._destination_finder = destination_finder
        self._cost_checker = cost_checker

    def plan(self, request: PlanTripRequest, progress: PlanningProgress) -> TripPlan:
        agent = create_agent(
            self._chat_model,
            [
                _build_find_destinations_tool(
                    self._destination_finder, request, progress
                ),
                _build_check_costs_tool(self._cost_checker, request, progress),
            ],
            system_prompt=PLANNER_SYSTEM_PROMPT,
            response_format=ToolStrategy(TripPlan),
            middleware=[
                ModelCallLimitMiddleware(
                    run_limit=PLANNER_MODEL_CALL_LIMIT, exit_behavior="end"
                )
            ],
            name=PLANNER_AGENT_NAME,
        )
        task = PLANNER_TASK_TEMPLATE.format(
            home_city=request.home_city,
            start_date=request.start_date.isoformat(),
            end_date=request.end_date.isoformat(),
            night_count=(request.end_date - request.start_date).days,
            interests=", ".join(request.interests),
            total_budget=request.total_budget,
            hotel_budget_per_night=request.hotel_budget_per_night,
            currency=request.currency.upper(),
            max_flight_hours=request.max_flight_hours,
            max_time_zone_difference_hours=request.max_time_zone_difference_hours,
            wants_restaurants_nearby="yes"
            if request.wants_restaurants_nearby
            else "no",
        )
        return run_for_structured_output(
            lambda: agent.invoke({"messages": [HumanMessage(task)]}),
            TripPlan,
            PLANNER_AGENT_NAME,
        )


def _build_find_destinations_tool(
    destination_finder: DestinationFinder,
    request: PlanTripRequest,
    progress: PlanningProgress,
) -> BaseTool:
    call_count = 0

    def find_destinations(excluded_destinations: list[str]) -> str:
        nonlocal call_count
        if call_count >= SUB_AGENT_CALL_LIMIT:
            raise ToolException(SCOUT_LIMIT_REACHED_MESSAGE)
        call_count += 1
        progress.report_scouting()
        try:
            shortlist = destination_finder.find_destinations(
                request, excluded_destinations
            )
        except AgentRunFailedError as error:
            raise ToolException(SCOUT_UNAVAILABLE_MESSAGE) from error
        progress.report_shortlist(
            [
                f"{candidate.city}, {candidate.country}"
                for candidate in shortlist.candidates
            ]
        )
        return shortlist.model_dump_json()

    return StructuredTool.from_function(
        func=find_destinations,
        name=FIND_DESTINATIONS_TOOL_NAME,
        description=FIND_DESTINATIONS_TOOL_DESCRIPTION,
        handle_tool_error=True,
    )


def _build_check_costs_tool(
    cost_checker: CostChecker, request: PlanTripRequest, progress: PlanningProgress
) -> BaseTool:
    call_count = 0

    def check_costs(destinations: list[str]) -> str:
        nonlocal call_count
        if call_count >= SUB_AGENT_CALL_LIMIT:
            raise ToolException(COST_CHECKER_LIMIT_REACHED_MESSAGE)
        call_count += 1
        progress.report_pricing(destinations)
        try:
            cost_report = cost_checker.check_costs(request, destinations)
        except AgentRunFailedError as error:
            raise ToolException(COST_CHECKER_UNAVAILABLE_MESSAGE) from error
        progress.report_choosing()
        return cost_report.model_dump_json()

    return StructuredTool.from_function(
        func=check_costs,
        name=CHECK_COSTS_TOOL_NAME,
        description=CHECK_COSTS_TOOL_DESCRIPTION,
        handle_tool_error=True,
    )
