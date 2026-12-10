from html import escape

from app.dtos.trip.destination_recommendation import DestinationRecommendation
from app.dtos.trip.plan_trip_request import PlanTripRequest
from app.dtos.trip.plan_trip_response import PlanTripResponse
from app.dtos.trip.planned_destination import PlannedDestination

MINUTES_PER_HOUR = 60


def build_trip_result_html(request: PlanTripRequest, response: PlanTripResponse) -> str:
    return _build_pick_html(request, response.recommendation) + _build_others_html(
        request, response.runner_ups
    )


def _build_pick_html(
    request: PlanTripRequest, recommendation: DestinationRecommendation
) -> str:
    destination = recommendation.destination
    return (
        '<section class="vg-pick">'
        '<div class="vg-chart">'
        f'<h2 class="vg-destination">{escape(destination.city)}</h2>'
        f'<p class="vg-country">{escape(destination.country)}</p>'
        f"{_build_route_html(request.home_city, destination)}"
        "</div>"
        f"{_build_budget_html(request, recommendation)}"
        f'<p class="vg-reason">{escape(destination.reason)}</p>'
        f"{_build_restaurants_html(destination.nearby_restaurants)}"
        "</section>"
    )


def _build_route_html(home_city: str, destination: PlannedDestination) -> str:
    flight_text = f"{_describe_flight_time(destination.flight_hours)} flight"
    return (
        '<div class="vg-route">'
        f'<span class="vg-route-end">{escape(home_city)}</span>'
        '<span class="vg-route-line" aria-hidden="true"></span>'
        f'<span class="vg-route-label">{flight_text}</span>'
        '<span class="vg-route-line" aria-hidden="true"></span>'
        f'<span class="vg-route-end">{escape(destination.city)}</span>'
        "</div>"
        f'<p class="vg-route-note">{_describe_time_difference(destination)}</p>'
    )


def _describe_flight_time(flight_hours: float) -> str:
    if flight_hours < 1:
        return f"{round(flight_hours * MINUTES_PER_HOUR)} min"
    return f"{round(flight_hours, 1):g} h"


def _describe_time_difference(destination: PlannedDestination) -> str:
    if destination.time_zone_difference_hours == 0:
        return "Same time zone as home"
    return f"{destination.time_zone_difference_hours:g} h time difference from home"


def _build_budget_html(
    request: PlanTripRequest, recommendation: DestinationRecommendation
) -> str:
    destination = recommendation.destination
    currency = request.currency.upper()
    bar_scale = max(recommendation.total_cost, request.total_budget)
    return (
        '<div class="vg-budget">'
        f'<p class="vg-budget-total"><strong>{recommendation.total_cost:,} {currency}'
        f"</strong> of your {request.total_budget:,} {currency} budget</p>"
        '<div class="vg-bar" aria-hidden="true">'
        f'<span class="vg-bar-flight" style="width:{_percent(destination.flight_cost, bar_scale)}%"></span>'
        f'<span class="vg-bar-hotel" style="width:{_percent(destination.hotel_cost, bar_scale)}%"></span>'
        f'<span class="vg-bar-food" style="width:{_percent(destination.food_cost, bar_scale)}%"></span>'
        f'<span class="vg-bar-limit" style="left:{_percent(request.total_budget, bar_scale)}%"></span>'
        "</div>"
        '<dl class="vg-costs">'
        f'<div><dt><span class="vg-key vg-key-flight"></span>Flight</dt><dd>{destination.flight_cost:,}</dd></div>'
        f'<div><dt><span class="vg-key vg-key-hotel"></span>Hotel</dt><dd>{destination.hotel_cost:,}</dd></div>'
        f'<div><dt><span class="vg-key vg-key-food"></span>Food</dt><dd>{destination.food_cost:,}</dd></div>'
        "</dl>"
        f"{_build_verdict_html(request, recommendation)}"
        "</div>"
    )


def _build_verdict_html(
    request: PlanTripRequest, recommendation: DestinationRecommendation
) -> str:
    if recommendation.is_within_budget:
        return '<p class="vg-verdict vg-verdict-within">Within your budget</p>'
    overspend = recommendation.total_cost - request.total_budget
    if overspend > 0:
        currency = request.currency.upper()
        return (
            '<p class="vg-verdict vg-verdict-over">'
            f"Over your budget by {overspend:,} {currency}</p>"
        )
    return (
        '<p class="vg-verdict vg-verdict-over">'
        "The hotel costs more than your nightly budget</p>"
    )


def _build_restaurants_html(restaurants: list[str]) -> str:
    if not restaurants:
        return ""
    restaurant_items = "".join(f"<li>{escape(name)}</li>" for name in restaurants)
    return (
        '<div class="vg-restaurants">'
        "<h3>Restaurants near your hotel</h3>"
        f"<ul>{restaurant_items}</ul>"
        "</div>"
    )


def _build_others_html(
    request: PlanTripRequest, runner_ups: list[DestinationRecommendation]
) -> str:
    if not runner_ups:
        return ""
    currency = request.currency.upper()
    runner_up_items = "".join(
        "<li>"
        f'<span class="vg-other-place">{escape(runner_up.destination.city)}, '
        f"{escape(runner_up.destination.country)}</span>"
        f'<span class="vg-other-cost">{runner_up.total_cost:,} {currency}</span>'
        f'<span class="vg-other-fit">'
        f"{'Within budget' if runner_up.is_within_budget else 'Over budget'}</span>"
        "</li>"
        for runner_up in runner_ups
    )
    return (
        '<section class="vg-others">'
        "<h3>Also worth a look</h3>"
        f"<ul>{runner_up_items}</ul>"
        "</section>"
    )


def _percent(amount: int, scale: int) -> str:
    if scale == 0:
        return "0"
    return f"{amount / scale * 100:.1f}"
