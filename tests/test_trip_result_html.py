import pytest

from app.dtos.trip.destination_recommendation import DestinationRecommendation
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.plan_trip_response import PlanTripResponse
from app.dtos.trip.planned_destination import PlannedDestination
from app.ui.trip_result_html import build_trip_result_html


def build_destination(**overrides: object) -> PlannedDestination:
    fields: dict[str, object] = {
        "city": "Split",
        "country": "Croatia",
        "reason": "Sea and islands.",
        "flight_hours": 3.5,
        "time_zone_difference_hours": 1,
        "flight_cost": 240,
        "hotel_cost": 770,
        "food_cost": 350,
        "nearby_restaurants": ["Konoba Matejuska"],
        **overrides,
    }
    return PlannedDestination.model_validate(fields)


def build_response(
    destination: PlannedDestination,
    total_cost: int = 1360,
    is_within_budget: bool = True,
    runner_ups: list[DestinationRecommendation] | None = None,
) -> PlanTripResponse:
    return PlanTripResponse(
        recommendation=DestinationRecommendation(
            destination=destination,
            total_cost=total_cost,
            is_within_budget=is_within_budget,
        ),
        runner_ups=runner_ups or [],
    )


def test_result_shows_destination_route_costs_and_verdict(
    trip_request: PlanTripRequest,
) -> None:
    result_html = build_trip_result_html(
        trip_request, build_response(build_destination())
    )

    assert '<h2 class="vg-destination">Split</h2>' in result_html
    assert '<p class="vg-country">Croatia</p>' in result_html
    assert '<span class="vg-route-label">3.5 h flight</span>' in result_html
    assert "1 h time difference from home" in result_html
    assert "<strong>1,360 EUR</strong> of your 2,000 EUR budget" in result_html
    assert '<span class="vg-bar-flight" style="width:12.0%"></span>' in result_html
    assert '<span class="vg-bar-limit" style="left:100.0%"></span>' in result_html
    assert "Within your budget" in result_html
    assert "<li>Konoba Matejuska</li>" in result_html


@pytest.mark.parametrize(
    "field_name",
    ["city", "country", "reason"],
    ids=["city", "country", "reason"],
)
def test_text_from_the_agents_is_escaped(
    trip_request: PlanTripRequest, field_name: str
) -> None:
    destination = build_destination(**{field_name: '<img src=x onerror="alert(1)">'})

    result_html = build_trip_result_html(trip_request, build_response(destination))

    assert "<img" not in result_html
    assert "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;" in result_html


def test_restaurant_names_and_home_city_are_escaped(
    trip_request: PlanTripRequest,
) -> None:
    destination = build_destination(nearby_restaurants=["<b>Fife</b>"])
    request = trip_request.model_copy(update={"home_city": "<i>Lisbon</i>"})

    result_html = build_trip_result_html(request, build_response(destination))

    assert "<li>&lt;b&gt;Fife&lt;/b&gt;</li>" in result_html
    assert "&lt;i&gt;Lisbon&lt;/i&gt;" in result_html


def test_over_budget_result_says_by_how_much_and_rescales_the_bar(
    trip_request: PlanTripRequest,
) -> None:
    destination = build_destination(flight_cost=500, hotel_cost=1000, food_cost=1000)

    result_html = build_trip_result_html(
        trip_request,
        build_response(destination, total_cost=2500, is_within_budget=False),
    )

    assert "Over your budget by 500 EUR" in result_html
    assert '<span class="vg-bar-flight" style="width:20.0%"></span>' in result_html
    assert '<span class="vg-bar-limit" style="left:80.0%"></span>' in result_html


@pytest.mark.parametrize(
    ("food_cost", "total_cost"),
    [(100, 1100), (1000, 2000)],
    ids=["total_under_budget", "total_exactly_at_budget"],
)
def test_hotel_over_nightly_budget_with_total_within_budget_says_so(
    trip_request: PlanTripRequest, food_cost: int, total_cost: int
) -> None:
    destination = build_destination(
        flight_cost=100, hotel_cost=900, food_cost=food_cost
    )

    result_html = build_trip_result_html(
        trip_request,
        build_response(destination, total_cost=total_cost, is_within_budget=False),
    )

    assert "The hotel costs more than your nightly budget" in result_html
    assert "Over your budget by" not in result_html


@pytest.mark.parametrize(
    ("flight_hours", "expected_label"),
    [(0.58, "35 min flight"), (1, "1 h flight"), (3.46, "3.5 h flight")],
    ids=["under_an_hour", "whole_hour", "rounded_to_one_decimal"],
)
def test_flight_time_is_shown_in_readable_units(
    trip_request: PlanTripRequest, flight_hours: float, expected_label: str
) -> None:
    destination = build_destination(flight_hours=flight_hours)

    result_html = build_trip_result_html(trip_request, build_response(destination))

    assert f'<span class="vg-route-label">{expected_label}</span>' in result_html


def test_same_time_zone_is_described_plainly(trip_request: PlanTripRequest) -> None:
    destination = build_destination(time_zone_difference_hours=0)

    result_html = build_trip_result_html(trip_request, build_response(destination))

    assert "Same time zone as home" in result_html


def test_result_without_restaurants_or_runner_ups_leaves_those_parts_out(
    trip_request: PlanTripRequest,
) -> None:
    destination = build_destination(nearby_restaurants=[])

    result_html = build_trip_result_html(trip_request, build_response(destination))

    assert "Restaurants near your hotel" not in result_html
    assert "Also worth a look" not in result_html


def test_runner_ups_show_place_cost_and_budget_fit(
    trip_request: PlanTripRequest,
) -> None:
    hvar = DestinationRecommendation(
        destination=build_destination(city="Hvar"),
        total_cost=2200,
        is_within_budget=False,
    )

    result_html = build_trip_result_html(
        trip_request, build_response(build_destination(), runner_ups=[hvar])
    )

    assert (
        '<li><span class="vg-other-place">Hvar, Croatia</span>'
        '<span class="vg-other-cost">2,200 EUR</span>'
        '<span class="vg-other-fit">Over budget</span></li>'
    ) in result_html
