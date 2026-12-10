from pydantic import BaseModel, ConfigDict, Field


class PlannedDestination(BaseModel):
    model_config = ConfigDict(frozen=True)

    city: str = Field(min_length=1, max_length=100)
    country: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1, max_length=800)
    flight_hours: float = Field(gt=0, le=24)
    time_zone_difference_hours: float = Field(ge=0, le=14)
    flight_cost: int = Field(ge=0)
    hotel_cost: int = Field(ge=0)
    food_cost: int = Field(ge=0)
    nearby_restaurants: list[str] = Field(max_length=5)
