from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool

from app.agents.prompts import SCOUT_SYSTEM_PROMPT, SCOUT_TASK_TEMPLATE
from app.agents.structured_run import run_for_structured_output
from app.dtos.trip.destination_shortlist import DestinationShortlist
from app.dtos.trip.plan_trip_request import PlanTripRequest

SCOUT_AGENT_NAME = "destination_scout"
SCOUT_MODEL_CALL_LIMIT = 6


class ScoutAgent:
    def __init__(self, chat_model: BaseChatModel, web_search_tool: BaseTool) -> None:
        self._agent = create_agent(
            chat_model,
            [web_search_tool],
            system_prompt=SCOUT_SYSTEM_PROMPT,
            response_format=ToolStrategy(DestinationShortlist),
            middleware=[
                ModelCallLimitMiddleware(
                    run_limit=SCOUT_MODEL_CALL_LIMIT, exit_behavior="end"
                )
            ],
            name=SCOUT_AGENT_NAME,
        )

    def find_destinations(
        self, request: PlanTripRequest, excluded_destinations: list[str]
    ) -> DestinationShortlist:
        task = SCOUT_TASK_TEMPLATE.format(
            home_city=request.home_city,
            start_date=request.start_date.isoformat(),
            end_date=request.end_date.isoformat(),
            interests=", ".join(request.interests),
            max_flight_hours=request.max_flight_hours,
            max_time_zone_difference_hours=request.max_time_zone_difference_hours,
            excluded_destinations="; ".join(excluded_destinations) or "none",
        )
        return run_for_structured_output(
            lambda: self._agent.invoke({"messages": [HumanMessage(task)]}),
            DestinationShortlist,
            SCOUT_AGENT_NAME,
        )
