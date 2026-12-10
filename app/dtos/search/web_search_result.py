from pydantic import BaseModel, ConfigDict, HttpUrl


class WebSearchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    url: HttpUrl
    content: str
