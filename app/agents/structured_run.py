import logging
from collections.abc import Callable, Mapping

from openai import OpenAIError
from pydantic import BaseModel

from app.agents.errors import AgentRunFailedError

logger = logging.getLogger(__name__)


def run_for_structured_output[OutputT: BaseModel](
    run_agent: Callable[[], Mapping[str, object]],
    output_type: type[OutputT],
    agent_name: str,
) -> OutputT:
    try:
        final_state = run_agent()
    except OpenAIError as error:
        logger.warning(
            "agent_run_failed",
            extra={"agent": agent_name, "failure": type(error).__name__},
        )
        raise AgentRunFailedError from error
    structured_output = final_state.get("structured_response")
    if not isinstance(structured_output, output_type):
        logger.warning(
            "agent_run_failed",
            extra={"agent": agent_name, "failure": "no_structured_answer"},
        )
        raise AgentRunFailedError
    logger.info("agent_run_completed", extra={"agent": agent_name})
    return structured_output
