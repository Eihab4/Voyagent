from pydantic import BaseModel, ConfigDict, Field


class DestinationCostEstimate(BaseModel):
    model_config = ConfigDict(frozen=True)

    city: str = Field(min_length=1, max_length=100)
    country: str = Field(min_length=1, max_length=100)
    flight_cost: int = Field(ge=0, description="Return flight for one person.")
    hotel_cost: int = Field(ge=0, description="Hotel for the whole stay.")
    food_cost: int = Field(ge=0, description="Food for the whole stay.")
    nearby_restaurants: list[str] = Field(max_length=5)
