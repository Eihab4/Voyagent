import logging
import os

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

logger = logging.getLogger(__name__)


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    openai_api_key: SecretStr = Field(min_length=1)
    tavily_api_key: SecretStr = Field(min_length=1)


def load_settings() -> Settings:
    load_dotenv()
    try:
        return Settings.model_validate(
            {
                "openai_api_key": os.getenv("OPENAI_API_KEY"),
                "tavily_api_key": os.getenv("TAVILY_API_KEY"),
            }
        )
    except ValidationError as error:
        invalid_settings = ",".join(str(detail["loc"][0]) for detail in error.errors())
        logger.error("settings_invalid", extra={"invalid_settings": invalid_settings})
        raise
