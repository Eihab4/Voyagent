from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool

from app.agents.prompts import COST_CHECK_TASK_TEMPLATE, COST_CHECKER_SYSTEM_PROMPT
from app.agents.structured_run import run_for_structured_output
from app.dtos.trip.cost_report import CostReport
from app.dtos.trip.plan_trip_request import PlanTripRequest

COST_CHECKER_AGENT_NAME = "cost_checker"
COST_CHECKER_MODEL_CALL_LIMIT = 8


class CostCheckerAgent:
    def __init__(self, chat_model: BaseChatModel, web_search_tool: BaseTool) -> None:
        self._agent = create_agent(
            chat_model,
            [web_search_tool],
            system_prompt=COST_CHECKER_SYSTEM_PROMPT,
            response_format=ToolStrategy(CostReport),
            middleware=[
                ModelCallLimitMiddleware(
                    run_limit=COST_CHECKER_MODEL_CALL_LIMIT, exit_behavior="end"
                )
            ],
            name=COST_CHECKER_AGENT_NAME,
        )

    def check_costs(
        self, request: PlanTripRequest, destinations: list[str]
    ) -> CostReport:
        task = COST_CHECK_TASK_TEMPLATE.format(
            home_city=request.home_city,
            start_date=request.start_date.isoformat(),
            end_date=request.end_date.isoformat(),
            night_count=(request.end_date - request.start_date).days,
            currency=request.currency.upper(),
            total_budget=request.total_budget,
            hotel_budget_per_night=request.hotel_budget_per_night,
            wants_restaurants_nearby="yes"
            if request.wants_restaurants_nearby
            else "no",
            destinations="; ".join(destinations),
        )
        return run_for_structured_output(
            lambda: self._agent.invoke({"messages": [HumanMessage(task)]}),
            CostReport,
            COST_CHECKER_AGENT_NAME,
        )
