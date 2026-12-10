import logging
import re
from collections.abc import Iterator

import pytest

from app.logging_setup import KeyValueFormatter, configure_logging


@pytest.fixture
def restore_root_logger() -> Iterator[None]:
    root_logger = logging.getLogger()
    saved_handlers = root_logger.handlers[:]
    saved_level = root_logger.level
    yield
    root_logger.handlers[:] = saved_handlers
    root_logger.setLevel(saved_level)


def test_format_appends_extra_fields_as_key_value_pairs() -> None:
    formatter = KeyValueFormatter("%(levelname)s %(name)s %(message)s")
    record = logging.makeLogRecord(
        {
            "name": "app.providers.tavily",
            "levelname": "WARNING",
            "msg": "web_search_failed",
            "failure": "TimeoutError",
            "result_count": 0,
        }
    )

    formatted_line = formatter.format(record)

    assert formatted_line == (
        "WARNING app.providers.tavily web_search_failed "
        "failure=TimeoutError result_count=0"
    )


def test_format_without_extra_fields_has_no_trailing_space() -> None:
    formatter = KeyValueFormatter("%(levelname)s %(name)s %(message)s")
    record = logging.makeLogRecord(
        {"name": "app.config", "levelname": "INFO", "msg": "settings_loaded"}
    )

    formatted_line = formatter.format(record)

    assert formatted_line == "INFO app.config settings_loaded"


@pytest.mark.usefixtures("restore_root_logger")
def test_configure_logging_writes_info_events_to_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging()

    logging.getLogger("app.providers.tavily").info(
        "web_search_completed", extra={"result_count": 3}
    )

    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} INFO app\.providers\.tavily "
        r"web_search_completed result_count=3\n",
        capsys.readouterr().err,
    )


@pytest.mark.usefixtures("restore_root_logger")
def test_configure_logging_drops_debug_events(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging()

    logging.getLogger("app.providers.tavily").debug("web_search_started")

    assert capsys.readouterr().err == ""
