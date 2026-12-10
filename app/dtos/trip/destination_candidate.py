from pydantic import BaseModel, ConfigDict, Field


class DestinationCandidate(BaseModel):
    model_config = ConfigDict(frozen=True)

    city: str = Field(min_length=1, max_length=100)
    country: str = Field(min_length=1, max_length=100)
    why_it_matches: str = Field(min_length=1, max_length=500)
    flight_hours: float = Field(
        gt=0, le=24, description="Usual flight time from the home city, in hours."
    )
    time_zone_difference_hours: float = Field(
        ge=0,
        le=14,
        description="Absolute difference from the home city's time zone, in hours.",
    )
