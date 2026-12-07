from __future__ import annotations

from sylvie.exceptions import AppError


def test_app_error_defaults() -> None:
    error = AppError("boom")

    assert error.key == "boom"
    assert error.status_code == 400
    assert error.kwargs == {}
    assert str(error) == "boom"


def test_app_error_custom_status_and_kwargs() -> None:
    error = AppError("not_found", status_code=404, item="x")

    assert error.status_code == 404
    assert error.kwargs == {"item": "x"}
