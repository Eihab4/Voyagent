from langchain_openai import ChatOpenAI
from tavily import TavilyClient

from app.agents.cost_checker import CostCheckerAgent
from app.agents.planner import PlannerAgent
from app.agents.scout import ScoutAgent
from app.config import Settings
from app.providers.tavily import TavilyWebSearcher
from app.services.trip_planning_service import TripPlanningService
from app.tools.web_search import build_web_search_tool

CHAT_MODEL_NAME = "gpt-5.4-mini"
CHAT_MODEL_TIMEOUT_SECONDS = 60.0
CHAT_MODEL_MAX_RETRIES = 2


def build_trip_planning_service(settings: Settings) -> TripPlanningService:
    chat_model = ChatOpenAI(
        model=CHAT_MODEL_NAME,
        api_key=settings.openai_api_key,
        timeout=CHAT_MODEL_TIMEOUT_SECONDS,
        max_retries=CHAT_MODEL_MAX_RETRIES,
    )
    web_search_tool = build_web_search_tool(
        TavilyWebSearcher(
            TavilyClient(api_key=settings.tavily_api_key.get_secret_value())
        )
    )
    planner = PlannerAgent(
        chat_model,
        ScoutAgent(chat_model, web_search_tool),
        CostCheckerAgent(chat_model, web_search_tool),
    )
    return TripPlanningService(planner)
