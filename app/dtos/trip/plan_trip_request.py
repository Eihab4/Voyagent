from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.enums.trip import Currency, Interest

MAX_TOTAL_BUDGET = 1_000_000
MAX_HOTEL_BUDGET_PER_NIGHT = 100_000
MAX_FLIGHT_HOURS = 20
MAX_TIME_ZONE_DIFFERENCE_HOURS = 12

HomeCity = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)
]


class PlanTripRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    home_city: HomeCity
    start_date: date
    end_date: date
    total_budget: int = Field(ge=1, le=MAX_TOTAL_BUDGET)
    hotel_budget_per_night: int = Field(ge=1, le=MAX_HOTEL_BUDGET_PER_NIGHT)
    currency: Currency
    interests: list[Interest] = Field(min_length=1, max_length=len(Interest))
    max_flight_hours: int = Field(ge=1, le=MAX_FLIGHT_HOURS)
    max_time_zone_difference_hours: int = Field(ge=0, le=MAX_TIME_ZONE_DIFFERENCE_HOURS)
    wants_restaurants_nearby: bool
