from datetime import date

import pytest
from pydantic import ValidationError

from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.enums.trip import Currency, Interest


def build_request_fields(**overrides: object) -> dict[str, object]:
    return {
        "home_city": "Lisbon",
        "start_date": "2027-06-01",
        "end_date": "2027-06-08",
        "total_budget": 2000,
        "hotel_budget_per_night": 120,
        "currency": "eur",
        "interests": ["nature", "sea"],
        "max_flight_hours": 4,
        "max_time_zone_difference_hours": 2,
        "wants_restaurants_nearby": True,
        **overrides,
    }


def test_valid_request_is_parsed_into_typed_fields() -> None:
    request = PlanTripRequest.model_validate(build_request_fields())

    assert request == PlanTripRequest(
        home_city="Lisbon",
        start_date=date(2027, 6, 1),
        end_date=date(2027, 6, 8),
        total_budget=2000,
        hotel_budget_per_night=120,
        currency=Currency.EUR,
        interests=[Interest.NATURE, Interest.SEA],
        max_flight_hours=4,
        max_time_zone_difference_hours=2,
        wants_restaurants_nearby=True,
    )


def test_home_city_is_stripped_of_surrounding_whitespace() -> None:
    request = PlanTripRequest.model_validate(
        build_request_fields(home_city="  Lisbon  ")
    )

    assert request.home_city == "Lisbon"


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("home_city", "Ur"),
        ("home_city", "A" * 100),
        ("home_city", "São Tomé"),
        ("total_budget", 1),
        ("total_budget", 1_000_000),
        ("hotel_budget_per_night", 1),
        ("hotel_budget_per_night", 100_000),
        ("max_flight_hours", 1),
        ("max_flight_hours", 20),
        ("max_time_zone_difference_hours", 0),
        ("max_time_zone_difference_hours", 12),
    ],
    ids=[
        "home_city_min_length",
        "home_city_max_length",
        "home_city_unicode",
        "total_budget_min",
        "total_budget_max",
        "hotel_budget_min",
        "hotel_budget_max",
        "flight_hours_min",
        "flight_hours_max",
        "time_zone_difference_min",
        "time_zone_difference_max",
    ],
)
def test_boundary_values_are_accepted(field_name: str, value: object) -> None:
    request = PlanTripRequest.model_validate(
        build_request_fields(**{field_name: value})
    )

    assert getattr(request, field_name) == value


def test_all_interests_at_once_are_accepted() -> None:
    every_interest = [
        "nature",
        "sea",
        "mountains",
        "culture",
        "food",
        "nightlife",
        "shopping",
        "quiet",
    ]

    request = PlanTripRequest.model_validate(
        build_request_fields(interests=every_interest)
    )

    assert request.interests == [
        Interest.NATURE,
        Interest.SEA,
        Interest.MOUNTAINS,
        Interest.CULTURE,
        Interest.FOOD,
        Interest.NIGHTLIFE,
        Interest.SHOPPING,
        Interest.QUIET,
    ]


@pytest.mark.parametrize(
    "overrides",
    [
        {"home_city": "U"},
        {"home_city": "A" * 101},
        {"home_city": "    "},
        {"home_city": None},
        {"total_budget": 0},
        {"total_budget": 1_000_001},
        {"total_budget": -50},
        {"hotel_budget_per_night": 0},
        {"hotel_budget_per_night": 100_001},
        {"max_flight_hours": 0},
        {"max_flight_hours": 21},
        {"max_time_zone_difference_hours": -1},
        {"max_time_zone_difference_hours": 13},
        {"interests": []},
        {"interests": ["skiing"]},
        {"currency": "jpy"},
        {"start_date": "next week"},
        {"wants_restaurants_nearby": "maybe"},
        {"travelers": 2},
    ],
    ids=[
        "home_city_below_min_length",
        "home_city_above_max_length",
        "home_city_blank",
        "home_city_null",
        "total_budget_below_min",
        "total_budget_above_max",
        "total_budget_negative",
        "hotel_budget_below_min",
        "hotel_budget_above_max",
        "flight_hours_below_min",
        "flight_hours_above_max",
        "time_zone_difference_below_min",
        "time_zone_difference_above_max",
        "no_interests",
        "unknown_interest",
        "unknown_currency",
        "unparseable_date",
        "non_boolean_restaurant_choice",
        "unknown_field",
    ],
)
def test_invalid_field_is_rejected(overrides: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        PlanTripRequest.model_validate(build_request_fields(**overrides))


def test_missing_field_is_rejected() -> None:
    fields = build_request_fields()
    del fields["currency"]

    with pytest.raises(ValidationError):
        PlanTripRequest.model_validate(fields)
