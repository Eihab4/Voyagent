from pydantic import BaseModel, ConfigDict, Field

from app.dtos.trip.destination_cost_estimate import DestinationCostEstimate


class CostReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    estimates: list[DestinationCostEstimate] = Field(max_length=5)
