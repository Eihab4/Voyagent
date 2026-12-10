from pydantic import BaseModel, ConfigDict, Field

from app.dtos.trip.destination_candidate import DestinationCandidate


class DestinationShortlist(BaseModel):
    model_config = ConfigDict(frozen=True)

    candidates: list[DestinationCandidate] = Field(max_length=5)
