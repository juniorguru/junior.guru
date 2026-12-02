import pytest

from jg.coop.lib.buttondown import (
    ButtondownError,
    subscriber_already_exists,
    subscriber_suppressed,
)


@pytest.mark.parametrize(
    "http_code, code, expected",
    [
        (400, "subscriber_already_exists", True),
        (400, "email_already_exists", True),
        (400, "subscriber_suppressed", False),
        (400, None, False),
        (404, "subscriber_already_exists", False),
    ],
)
def test_subscriber_already_exists(http_code: int, code: str | None, expected: bool):
    error = ButtondownError("...", http_code=http_code, code=code)

    assert subscriber_already_exists(error) is expected


@pytest.mark.parametrize(
    "http_code, code, expected",
    [
        (400, "subscriber_suppressed", True),
        (400, "subscriber_already_exists", False),
        (400, None, False),
        (404, "subscriber_suppressed", False),
    ],
)
def test_subscriber_suppressed(http_code: int, code: str | None, expected: bool):
    error = ButtondownError("...", http_code=http_code, code=code)

    assert subscriber_suppressed(error) is expected
