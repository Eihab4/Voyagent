from langchain_core.tools import BaseTool, StructuredTool, ToolException
from pydantic import TypeAdapter

from app.dtos.search.web_search_result import WebSearchResult
from app.providers.tavily import WebSearcher, WebSearchFailedError

WEB_SEARCH_TOOL_NAME = "search_web"
WEB_SEARCH_TOOL_DESCRIPTION = (
    "Search the web for current travel information such as flights, hotels, "
    "prices, weather, events and opening hours. Takes a search query and returns "
    "a JSON list of results, each with a url and content."
)
WEB_SEARCH_UNAVAILABLE_MESSAGE = (
    "Web search is unavailable right now. Continue without it."
)

_WEB_SEARCH_RESULTS = TypeAdapter(list[WebSearchResult])


def build_web_search_tool(web_searcher: WebSearcher) -> BaseTool:
    def search_web(query: str) -> str:
        try:
            results = web_searcher.search(query)
        except WebSearchFailedError as error:
            raise ToolException(WEB_SEARCH_UNAVAILABLE_MESSAGE) from error
        return _WEB_SEARCH_RESULTS.dump_json(results).decode()

    return StructuredTool.from_function(
        func=search_web,
        name=WEB_SEARCH_TOOL_NAME,
        description=WEB_SEARCH_TOOL_DESCRIPTION,
        handle_tool_error=True,
    )
