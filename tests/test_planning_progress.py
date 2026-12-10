from app.enums.planning import PlanningStage
from app.ui.planning_progress import PlanningProgressSnapshot, PlanningProgressTracker

SHORTLIST = ["Faro, Portugal", "Tavira, Portugal"]


def test_new_tracker_has_no_stage_and_no_places() -> None:
    tracker = PlanningProgressTracker()

    snapshot = tracker.snapshot()

    assert snapshot == PlanningProgressSnapshot()


def test_report_scouting_moves_to_scouting() -> None:
    tracker = PlanningProgressTracker()

    tracker.report_scouting()

    assert tracker.snapshot() == PlanningProgressSnapshot(stage=PlanningStage.SCOUTING)


def test_report_shortlist_keeps_scouting_and_records_places() -> None:
    tracker = PlanningProgressTracker()
    tracker.report_scouting()

    tracker.report_shortlist(SHORTLIST)

    assert tracker.snapshot() == PlanningProgressSnapshot(
        stage=PlanningStage.SCOUTING,
        shortlisted_destinations=("Faro, Portugal", "Tavira, Portugal"),
    )


def test_report_pricing_keeps_the_shortlist() -> None:
    tracker = PlanningProgressTracker()
    tracker.report_shortlist(SHORTLIST)

    tracker.report_pricing(["Faro, Portugal"])

    assert tracker.snapshot() == PlanningProgressSnapshot(
        stage=PlanningStage.PRICING,
        shortlisted_destinations=("Faro, Portugal", "Tavira, Portugal"),
        priced_destinations=("Faro, Portugal",),
    )


def test_report_choosing_keeps_shortlist_and_priced_places() -> None:
    tracker = PlanningProgressTracker()
    tracker.report_shortlist(SHORTLIST)
    tracker.report_pricing(SHORTLIST)

    tracker.report_choosing()

    assert tracker.snapshot() == PlanningProgressSnapshot(
        stage=PlanningStage.CHOOSING,
        shortlisted_destinations=("Faro, Portugal", "Tavira, Portugal"),
        priced_destinations=("Faro, Portugal", "Tavira, Portugal"),
    )


def test_scouting_again_clears_places_from_the_earlier_search() -> None:
    tracker = PlanningProgressTracker()
    tracker.report_shortlist(SHORTLIST)
    tracker.report_pricing(SHORTLIST)

    tracker.report_scouting()

    assert tracker.snapshot() == PlanningProgressSnapshot(stage=PlanningStage.SCOUTING)


def test_snapshot_does_not_change_when_the_tracker_moves_on() -> None:
    tracker = PlanningProgressTracker()
    tracker.report_scouting()
    earlier_snapshot = tracker.snapshot()

    tracker.report_choosing()

    assert earlier_snapshot == PlanningProgressSnapshot(stage=PlanningStage.SCOUTING)
