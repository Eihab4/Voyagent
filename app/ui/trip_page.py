import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import streamlit as st
from pydantic import ValidationError
from streamlit.delta_generator import DeltaGenerator

from app.config import load_settings
from app.dependencies import build_trip_planning_service
from app.dtos.trip.plan_trip_request import (
    MAX_FLIGHT_HOURS,
    MAX_HOTEL_BUDGET_PER_NIGHT,
    MAX_TIME_ZONE_DIFFERENCE_HOURS,
    MAX_TOTAL_BUDGET,
    PlanTripRequest,
)
from app.dtos.trip.plan_trip_response import PlanTripResponse
from app.enums.trip import Currency, Interest
from app.services.trip_planning_service import (
    MAX_TRIP_NIGHTS,
    InvalidTripDatesError,
    TripPlanningFailedError,
    TripPlanningService,
)
from app.ui.page_styles import PAGE_STYLES
from app.ui.planning_progress import (
    PlanningProgressSnapshot,
    PlanningProgressTracker,
)
from app.ui.planning_progress_html import (
    build_idle_team_html,
    build_planning_progress_html,
)
from app.ui.trip_result_html import build_trip_result_html

PAGE_TITLE = "Voyagent"
PAGE_ICON_PATH = Path(__file__).parent / "assets" / "voyagent_icon.png"
PROGRESS_REFRESH_SECONDS = 0.4
TRIP_RESULT_KEY = "trip_result"
DEFAULT_START_OFFSET_DAYS = 30
DEFAULT_TRIP_NIGHTS = 7
DEFAULT_TOTAL_BUDGET = 2000
DEFAULT_HOTEL_BUDGET_PER_NIGHT = 120
DEFAULT_MAX_FLIGHT_HOURS = 4
DEFAULT_MAX_TIME_ZONE_DIFFERENCE_HOURS = 2
DEFAULT_INTERESTS = [Interest.NATURE, Interest.SEA]
CURRENCY_OPTIONS: list[Currency] = list(Currency)
INTEREST_OPTIONS: list[Interest] = list(Interest)
BUDGET_STEP = 50
HOTEL_BUDGET_STEP = 10

INTEREST_LABELS = {
    Interest.NATURE: "Nature",
    Interest.SEA: "Sea",
    Interest.MOUNTAINS: "Mountains",
    Interest.CULTURE: "Culture",
    Interest.FOOD: "Food",
    Interest.NIGHTLIFE: "Nightlife",
    Interest.SHOPPING: "Shopping",
    Interest.QUIET: "Quiet places",
}

FIELD_ERROR_MESSAGES = {
    "home_city": "Add the city you're leaving from.",
    "interests": "Pick at least one thing you're into.",
    "total_budget": "Set a total budget above zero.",
    "hotel_budget_per_night": "Set a hotel budget above zero.",
}

MASTHEAD_HTML = (
    '<header class="vg-masthead">'
    '<div class="vg-brand"><span class="vg-mark" aria-hidden="true"></span>'
    '<h1 class="vg-wordmark">Voyagent</h1></div>'
    '<p class="vg-tagline">Tell it what you like and what you can spend. '
    "Three agents find the one place that fits.</p>"
    "</header>"
)

MISSING_KEYS_MESSAGE = (
    "Add OPENAI_API_KEY and TAVILY_API_KEY to your .env file, then reload the page."
)
INVALID_DATES_MESSAGE = (
    f"Pick a return date 1 to {MAX_TRIP_NIGHTS} nights after you leave."
)
PLANNING_FAILED_MESSAGE = (
    "The agents couldn't finish because OpenAI or the web search didn't answer. "
    "Try again in a minute."
)
MISSING_RETURN_DATE_MESSAGE = "Pick a return date as well."
INVALID_FORM_MESSAGE = "Check your trip details and try again."


@st.cache_resource
def get_trip_planning_service() -> TripPlanningService:
    return build_trip_planning_service(load_settings())


def render_trip_page() -> None:
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON_PATH, layout="wide")
    st.html(PAGE_STYLES)
    st.html(MASTHEAD_HTML)
    form_column, result_column = st.columns([5, 7], gap="large")
    with form_column:
        request = _read_trip_form()
    with result_column:
        message_area = st.container()
        result_slot = st.empty()
        if request is not None:
            _plan_trip(request, message_area, result_slot)
        _show_trip_result(result_slot)


def _read_trip_form() -> PlanTripRequest | None:
    today = date.today()
    default_start_date = today + timedelta(days=DEFAULT_START_OFFSET_DAYS)
    with st.form("trip_form", border=False):
        home_city = st.text_input("Leaving from", placeholder="City you fly from")
        travel_dates = st.date_input(
            "Dates",
            value=(
                default_start_date,
                default_start_date + timedelta(days=DEFAULT_TRIP_NIGHTS),
            ),
            min_value=today + timedelta(days=1),
        )
        total_budget_column, hotel_budget_column, currency_column = st.columns(
            [5, 5, 3]
        )
        total_budget = total_budget_column.number_input(
            "Total budget",
            min_value=1,
            max_value=MAX_TOTAL_BUDGET,
            value=DEFAULT_TOTAL_BUDGET,
            step=BUDGET_STEP,
        )
        hotel_budget_per_night = hotel_budget_column.number_input(
            "Hotel per night",
            min_value=1,
            max_value=MAX_HOTEL_BUDGET_PER_NIGHT,
            value=DEFAULT_HOTEL_BUDGET_PER_NIGHT,
            step=HOTEL_BUDGET_STEP,
        )
        currency = currency_column.selectbox(
            "Currency", CURRENCY_OPTIONS, format_func=lambda option: option.upper()
        )
        interests = st.pills(
            "What you're into",
            INTEREST_OPTIONS,
            selection_mode="multi",
            default=DEFAULT_INTERESTS,
            format_func=lambda option: INTEREST_LABELS[option],
        )
        flight_column, time_difference_column = st.columns(2)
        max_flight_hours = flight_column.slider(
            "Longest flight",
            min_value=1,
            max_value=MAX_FLIGHT_HOURS,
            value=DEFAULT_MAX_FLIGHT_HOURS,
            format="%d h",
        )
        max_time_zone_difference_hours = time_difference_column.slider(
            "Biggest time difference",
            min_value=0,
            max_value=MAX_TIME_ZONE_DIFFERENCE_HOURS,
            value=DEFAULT_MAX_TIME_ZONE_DIFFERENCE_HOURS,
            format="%d h",
        )
        wants_restaurants_nearby = st.toggle(
            "Restaurants within walking distance", value=True
        )
        is_submitted = st.form_submit_button(
            "Find my place", type="primary", width="stretch"
        )
    if not is_submitted:
        return None
    if not isinstance(travel_dates, tuple) or len(travel_dates) != 2:
        st.error(MISSING_RETURN_DATE_MESSAGE)
        return None
    start_date, end_date = travel_dates
    try:
        return PlanTripRequest(
            home_city=home_city,
            start_date=start_date,
            end_date=end_date,
            total_budget=total_budget,
            hotel_budget_per_night=hotel_budget_per_night,
            currency=currency,
            interests=interests,
            max_flight_hours=max_flight_hours,
            max_time_zone_difference_hours=max_time_zone_difference_hours,
            wants_restaurants_nearby=wants_restaurants_nearby,
        )
    except ValidationError as error:
        first_invalid_field = str(error.errors()[0]["loc"][0])
        st.error(FIELD_ERROR_MESSAGES.get(first_invalid_field, INVALID_FORM_MESSAGE))
        return None


def _plan_trip(
    request: PlanTripRequest, message_area: DeltaGenerator, result_slot: DeltaGenerator
) -> None:
    try:
        trip_planning_service = get_trip_planning_service()
    except ValidationError:
        message_area.error(MISSING_KEYS_MESSAGE)
        return
    try:
        response = _plan_trip_with_progress(trip_planning_service, request, result_slot)
    except InvalidTripDatesError:
        message_area.error(INVALID_DATES_MESSAGE)
        return
    except TripPlanningFailedError:
        message_area.error(PLANNING_FAILED_MESSAGE)
        return
    st.session_state[TRIP_RESULT_KEY] = (request, response)


def _plan_trip_with_progress(
    trip_planning_service: TripPlanningService,
    request: PlanTripRequest,
    result_slot: DeltaGenerator,
) -> PlanTripResponse:
    progress_tracker = PlanningProgressTracker()
    executor = ThreadPoolExecutor(max_workers=1)
    planned_trip = executor.submit(
        trip_planning_service.plan_trip, request, progress_tracker
    )
    # Don't wait on exit: if the visitor reruns the page mid-plan, Streamlit stops
    # this script and the rerun must not block until the agents finish.
    executor.shutdown(wait=False)
    shown_snapshot: PlanningProgressSnapshot | None = None
    while not planned_trip.done():
        snapshot = progress_tracker.snapshot()
        if snapshot != shown_snapshot:
            result_slot.html(build_planning_progress_html(snapshot))
            shown_snapshot = snapshot
        time.sleep(PROGRESS_REFRESH_SECONDS)
    return planned_trip.result()


def _show_trip_result(result_slot: DeltaGenerator) -> None:
    stored_result = st.session_state.get(TRIP_RESULT_KEY)
    if stored_result is None:
        result_slot.html(build_idle_team_html())
        return
    request, response = stored_result
    if isinstance(request, PlanTripRequest) and isinstance(response, PlanTripResponse):
        result_slot.html(build_trip_result_html(request, response))
