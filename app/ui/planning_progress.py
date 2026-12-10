import threading
from dataclasses import dataclass

from app.enums.planning import PlanningStage


@dataclass(frozen=True)
class PlanningProgressSnapshot:
    stage: PlanningStage | None = None
    shortlisted_destinations: tuple[str, ...] = ()
    priced_destinations: tuple[str, ...] = ()


class PlanningProgressTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._snapshot = PlanningProgressSnapshot()

    def report_scouting(self) -> None:
        with self._lock:
            self._snapshot = PlanningProgressSnapshot(stage=PlanningStage.SCOUTING)

    def report_shortlist(self, destinations: list[str]) -> None:
        with self._lock:
            self._snapshot = PlanningProgressSnapshot(
                stage=PlanningStage.SCOUTING,
                shortlisted_destinations=tuple(destinations),
            )

    def report_pricing(self, destinations: list[str]) -> None:
        with self._lock:
            self._snapshot = PlanningProgressSnapshot(
                stage=PlanningStage.PRICING,
                shortlisted_destinations=self._snapshot.shortlisted_destinations,
                priced_destinations=tuple(destinations),
            )

    def report_choosing(self) -> None:
        with self._lock:
            self._snapshot = PlanningProgressSnapshot(
                stage=PlanningStage.CHOOSING,
                shortlisted_destinations=self._snapshot.shortlisted_destinations,
                priced_destinations=self._snapshot.priced_destinations,
            )

    def snapshot(self) -> PlanningProgressSnapshot:
        with self._lock:
            return self._snapshot
