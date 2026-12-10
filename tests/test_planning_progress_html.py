import pytest

from app.enums.planning import PlanningStage
from app.ui.planning_progress import PlanningProgressSnapshot
from app.ui.planning_progress_html import (
    build_idle_team_html,
    build_planning_progress_html,
)

PLACES = ("Faro, Portugal", "Tavira, Portugal", "Valencia, Spain")

IDLE_SCOUT_HTML = (
    '<li class="vg-stop vg-stop-idle"><span class="vg-stop-name">Scout</span>'
    '<span class="vg-stop-detail">Finds places that match what you\'re into, '
    "within your flight and time-difference limits.</span></li>"
)
IDLE_PLANNER_HTML = (
    '<li class="vg-stop vg-stop-idle"><span class="vg-stop-name">Planner</span>'
    '<span class="vg-stop-detail">Picks the one that fits you best and says why.'
    "</span></li>"
)
WAITING_COST_CHECKER_HTML = (
    '<li class="vg-stop vg-stop-waiting"><span class="vg-stop-name">Cost checker'
    '<span class="vg-hidden">, waiting</span></span>'
    '<span class="vg-stop-detail">Prices the flight, hotel and food for each place.'
    "</span></li>"
)


def build_stop_html(state: str, name: str, detail: str) -> str:
    return (
        f'<li class="vg-stop vg-stop-{state}"><span class="vg-stop-name">{name}'
        f'<span class="vg-hidden">, {state_label(state)}</span></span>'
        f'<span class="vg-stop-detail">{detail}</span></li>'
    )


def state_label(state: str) -> str:
    return {"active": "working", "done": "done", "waiting": "waiting"}[state]


def test_idle_team_invites_the_visitor_to_start() -> None:
    team_html = build_idle_team_html()

    assert '<h2 class="vg-destination">Where to?</h2>' in team_html
    assert (
        '<p class="vg-team-lead">Fill in your trip and press Find my place. '
        "Three agents take it from there.</p>"
    ) in team_html


def test_idle_team_describes_each_agent_job_without_a_state() -> None:
    team_html = build_idle_team_html()

    assert IDLE_SCOUT_HTML in team_html
    assert IDLE_PLANNER_HTML in team_html
    assert "vg-hidden" not in team_html


def test_progress_tells_the_visitor_the_agents_are_working() -> None:
    progress_html = build_planning_progress_html(PlanningProgressSnapshot())

    assert (
        '<p class="vg-team-lead">Your agents are on it. '
        "This usually takes about a minute.</p>"
    ) in progress_html


def test_progress_before_any_agent_starts_shows_every_stop_waiting() -> None:
    progress_html = build_planning_progress_html(PlanningProgressSnapshot())

    assert progress_html.count("vg-stop-waiting") == 3
    assert WAITING_COST_CHECKER_HTML in progress_html


@pytest.mark.parametrize(
    ("snapshot", "expected_stop_html"),
    [
        (
            PlanningProgressSnapshot(stage=PlanningStage.SCOUTING),
            build_stop_html("active", "Scout", "Looking for places that fit."),
        ),
        (
            PlanningProgressSnapshot(
                stage=PlanningStage.SCOUTING, shortlisted_destinations=PLACES
            ),
            build_stop_html("active", "Scout", "Found Faro, Tavira and Valencia."),
        ),
        (
            PlanningProgressSnapshot(
                stage=PlanningStage.PRICING,
                shortlisted_destinations=PLACES,
                priced_destinations=PLACES,
            ),
            build_stop_html("done", "Scout", "Found Faro, Tavira and Valencia."),
        ),
        (
            PlanningProgressSnapshot(
                stage=PlanningStage.PRICING,
                shortlisted_destinations=PLACES,
                priced_destinations=PLACES,
            ),
            build_stop_html(
                "active", "Cost checker", "Pricing Faro, Tavira and Valencia."
            ),
        ),
        (
            PlanningProgressSnapshot(stage=PlanningStage.PRICING),
            build_stop_html("active", "Cost checker", "Pricing each place."),
        ),
        (
            PlanningProgressSnapshot(
                stage=PlanningStage.CHOOSING, priced_destinations=PLACES[:2]
            ),
            build_stop_html("done", "Cost checker", "Priced Faro and Tavira."),
        ),
        (
            PlanningProgressSnapshot(stage=PlanningStage.CHOOSING),
            build_stop_html(
                "done",
                "Cost checker",
                "Prices the flight, hotel and food for each place.",
            ),
        ),
        (
            PlanningProgressSnapshot(stage=PlanningStage.CHOOSING),
            build_stop_html(
                "active", "Planner", "Weighing the options and writing up the pick."
            ),
        ),
        (
            PlanningProgressSnapshot(stage=PlanningStage.SCOUTING),
            build_stop_html(
                "waiting", "Planner", "Picks the one that fits you best and says why."
            ),
        ),
    ],
    ids=[
        "scout_searching",
        "scout_found_places",
        "scout_done_while_pricing",
        "cost_checker_pricing_places",
        "cost_checker_pricing_unnamed_places",
        "cost_checker_done_two_places",
        "cost_checker_done_without_places",
        "planner_choosing",
        "planner_waiting_while_scouting",
    ],
)
def test_progress_shows_each_stop_state_and_detail(
    snapshot: PlanningProgressSnapshot, expected_stop_html: str
) -> None:
    progress_html = build_planning_progress_html(snapshot)

    assert expected_stop_html in progress_html


@pytest.mark.parametrize(
    ("shortlisted_destinations", "expected_detail"),
    [
        (("Faro, Portugal",), "Found Faro."),
        (("Faro",), "Found Faro."),
        (("  Faro  , Portugal",), "Found Faro."),
        (("<b>Faro</b>, Portugal",), "Found &lt;b&gt;Faro&lt;/b&gt;."),
    ],
    ids=["city_and_country", "city_only", "padded_city", "markup_in_name"],
)
def test_progress_shows_place_names_as_plain_city_text(
    shortlisted_destinations: tuple[str, ...], expected_detail: str
) -> None:
    snapshot = PlanningProgressSnapshot(
        stage=PlanningStage.SCOUTING,
        shortlisted_destinations=shortlisted_destinations,
    )

    progress_html = build_planning_progress_html(snapshot)

    assert f'<span class="vg-stop-detail">{expected_detail}</span>' in progress_html
