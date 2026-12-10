from pydantic import BaseModel, ConfigDict, Field

from app.dtos.trip.planned_destination import PlannedDestination


class TripPlan(BaseModel):
    model_config = ConfigDict(frozen=True)

    recommendation: PlannedDestination
    runner_ups: list[PlannedDestination] = Field(max_length=2)
