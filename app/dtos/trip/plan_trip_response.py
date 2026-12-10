from pydantic import BaseModel, ConfigDict

from app.dtos.trip.destination_recommendation import DestinationRecommendation


class PlanTripResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    recommendation: DestinationRecommendation
    runner_ups: list[DestinationRecommendation]
