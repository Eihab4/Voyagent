import os

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    openai_api_key: SecretStr = Field(min_length=1)
    tavily_api_key: SecretStr = Field(min_length=1)


def load_settings() -> Settings:
    load_dotenv()
    return Settings.model_validate(
        {
            "openai_api_key": os.getenv("OPENAI_API_KEY"),
            "tavily_api_key": os.getenv("TAVILY_API_KEY"),
        }
    )
