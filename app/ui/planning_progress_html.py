from enum import StrEnum
from html import escape

from app.enums.planning import PlanningStage
from app.ui.planning_progress import PlanningProgressSnapshot

STAGE_ORDER = [PlanningStage.SCOUTING, PlanningStage.PRICING, PlanningStage.CHOOSING]

AGENT_NAMES = {
    PlanningStage.SCOUTING: "Scout",
    PlanningStage.PRICING: "Cost checker",
    PlanningStage.CHOOSING: "Planner",
}

AGENT_JOBS = {
    PlanningStage.SCOUTING: (
        "Finds places that match what you're into, within your flight and "
        "time-difference limits."
    ),
    PlanningStage.PRICING: "Prices the flight, hotel and food for each place.",
    PlanningStage.CHOOSING: "Picks the one that fits you best and says why.",
}

IDLE_LEAD = (
    "Fill in your trip and press Find my place. Three agents take it from there."
)
WORKING_LEAD = "Your agents are on it. This usually takes about a minute."
SEARCHING_DETAIL = "Looking for places that fit."
PRICING_FALLBACK_DETAIL = "Pricing each place."
CHOOSING_DETAIL = "Weighing the options and writing up the pick."


class StopState(StrEnum):
    IDLE = "idle"
    WAITING = "waiting"
    ACTIVE = "active"
    DONE = "done"


STOP_STATE_LABELS = {
    StopState.IDLE: "",
    StopState.WAITING: "waiting",
    StopState.ACTIVE: "working",
    StopState.DONE: "done",
}


def build_idle_team_html() -> str:
    return _build_team_html(IDLE_LEAD, PlanningProgressSnapshot(), is_working=False)


def build_planning_progress_html(snapshot: PlanningProgressSnapshot) -> str:
    return _build_team_html(WORKING_LEAD, snapshot, is_working=True)


def _build_team_html(
    lead: str, snapshot: PlanningProgressSnapshot, *, is_working: bool
) -> str:
    stops_html = "".join(
        _build_stop_html(stage, _find_stop_state(stage, snapshot, is_working), snapshot)
        for stage in STAGE_ORDER
    )
    return (
        '<section class="vg-chart vg-team">'
        '<h2 class="vg-destination">Where to?</h2>'
        f'<p class="vg-team-lead">{lead}</p>'
        f'<ol class="vg-stops" aria-live="polite">{stops_html}</ol>'
        "</section>"
    )


def _find_stop_state(
    stage: PlanningStage, snapshot: PlanningProgressSnapshot, is_working: bool
) -> StopState:
    if not is_working:
        return StopState.IDLE
    if snapshot.stage is None:
        return StopState.WAITING
    stage_position = STAGE_ORDER.index(stage)
    current_position = STAGE_ORDER.index(snapshot.stage)
    if stage_position < current_position:
        return StopState.DONE
    if stage_position == current_position:
        return StopState.ACTIVE
    return StopState.WAITING


def _build_stop_html(
    stage: PlanningStage, stop_state: StopState, snapshot: PlanningProgressSnapshot
) -> str:
    state_label = STOP_STATE_LABELS[stop_state]
    hidden_state_html = (
        f'<span class="vg-hidden">, {state_label}</span>' if state_label else ""
    )
    return (
        f'<li class="vg-stop vg-stop-{stop_state}">'
        f'<span class="vg-stop-name">{AGENT_NAMES[stage]}{hidden_state_html}</span>'
        f'<span class="vg-stop-detail">'
        f"{_describe_stop(stage, stop_state, snapshot)}</span>"
        "</li>"
    )


def _describe_stop(
    stage: PlanningStage, stop_state: StopState, snapshot: PlanningProgressSnapshot
) -> str:
    if stop_state in (StopState.IDLE, StopState.WAITING):
        return AGENT_JOBS[stage]
    if stage is PlanningStage.SCOUTING:
        if snapshot.shortlisted_destinations:
            return f"Found {_join_city_names(snapshot.shortlisted_destinations)}."
        return SEARCHING_DETAIL if stop_state is StopState.ACTIVE else AGENT_JOBS[stage]
    if stage is PlanningStage.PRICING:
        if not snapshot.priced_destinations:
            if stop_state is StopState.ACTIVE:
                return PRICING_FALLBACK_DETAIL
            return AGENT_JOBS[stage]
        if stop_state is StopState.DONE:
            return f"Priced {_join_city_names(snapshot.priced_destinations)}."
        return f"Pricing {_join_city_names(snapshot.priced_destinations)}."
    return CHOOSING_DETAIL


def _join_city_names(places: tuple[str, ...]) -> str:
    escaped_names = [escape(_extract_city_name(place)) for place in places]
    if len(escaped_names) == 1:
        return escaped_names[0]
    return f"{', '.join(escaped_names[:-1])} and {escaped_names[-1]}"


def _extract_city_name(place: str) -> str:
    city, _, _ = place.partition(",")
    return city.strip() or place
