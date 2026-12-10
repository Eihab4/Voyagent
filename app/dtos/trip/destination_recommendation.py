from pydantic import BaseModel, ConfigDict

from app.dtos.trip.planned_destination import PlannedDestination


class DestinationRecommendation(BaseModel):
    model_config = ConfigDict(frozen=True)

    destination: PlannedDestination
    total_cost: int
    is_within_budget: bool
