from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest

from sylvie.bot.cogs import birthday as bc
from sylvie.bot.ui.embeds import birthday as be
from sylvie.exceptions import AppError
from sylvie.i18n.translator import Translator


def test_validate_date_ok() -> None:
    bc._validate_date(29, 2, 2024)


def test_validate_date_invalid_day() -> None:
    with pytest.raises(AppError) as exc:
        bc._validate_date(31, 2, None)

    assert exc.value.key == "birthday_invalid_date"


def test_validate_date_invalid_month() -> None:
    with pytest.raises(AppError) as exc:
        bc._validate_date(1, 13, None)

    assert exc.value.key == "birthday_invalid_date"


def test_validate_date_invalid_year(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bc, "_today", lambda: date(2026, 1, 1))

    with pytest.raises(AppError) as exc:
        bc._validate_date(1, 1, 1800)
    assert exc.value.key == "birthday_invalid_year"

    with pytest.raises(AppError) as exc:
        bc._validate_date(1, 1, 2027)
    assert exc.value.key == "birthday_invalid_year"


def test_is_birthday_today_normal() -> None:
    expression = bc._is_birthday_today(date(2026, 5, 10))
    sql = str(expression.compile(compile_kwargs={"literal_binds": True}))

    assert "month = 5" in sql
    assert "day = 10" in sql
    assert "month = 2" not in sql


def test_is_birthday_today_feb_29_on_non_leap_year() -> None:
    expression = bc._is_birthday_today(date(2026, 3, 1))
    sql = str(expression.compile(compile_kwargs={"literal_binds": True}))

    assert "month = 3" in sql
    assert "month = 2" in sql
    assert "day = 29" in sql


def test_is_birthday_today_feb_29_on_leap_year() -> None:
    expression = bc._is_birthday_today(date(2024, 3, 1))
    sql = str(expression.compile(compile_kwargs={"literal_binds": True}))

    assert "month = 2" not in sql


def test_build_notification_plan() -> None:
    entries = [(1, 10, 2000), (1, 11, None), (2, 12, None), (3, 13, None)]
    settings = {
        1: (True, 100),
        2: (False, 200),
    }

    plan = bc.build_notification_plan(entries, settings)  # ty: ignore[invalid-argument-type]

    assert plan == {1: [(10, 2000), (11, None)]}


def test_build_notification_plan_empty() -> None:
    assert bc.build_notification_plan([], {}) == {}


def test_format_date() -> None:
    assert be._format_date(1, 2) == "01.02"
    assert be._format_date(12, 11) == "12.11"


def test_timestamp_is_int() -> None:
    assert isinstance(be._timestamp(date(2026, 1, 1)), int)


def test_next_occurrence_today() -> None:
    assert be._next_occurrence(1, 1, date(2026, 1, 1)) == date(2026, 1, 1)


def test_next_occurrence_past_moves_to_next_year() -> None:
    assert be._next_occurrence(1, 1, date(2026, 1, 2)) == date(2027, 1, 1)


def test_next_occurrence_leap_day_non_leap_year() -> None:
    assert be._next_occurrence(29, 2, date(2026, 1, 1)) == date(2026, 3, 1)


def test_next_occurrence_leap_day_leap_year() -> None:
    assert be._next_occurrence(29, 2, date(2024, 1, 1)) == date(2024, 2, 29)


def test_paginate_lines_single_page() -> None:
    assert be._paginate_lines(["a", "b"]) == ["a\nb"]


def test_paginate_lines_splits_pages() -> None:
    line = "x" * (be.MAX_DESCRIPTION_LENGTH - 5)

    pages = be._paginate_lines([line, line])

    assert len(pages) == 2


def test_paginate_lines_truncates_long_line() -> None:
    line = "x" * (be.MAX_DESCRIPTION_LENGTH + 10)

    pages = be._paginate_lines([line])

    assert len(pages) == 1
    assert len(pages[0]) == be.MAX_DESCRIPTION_LENGTH
    assert pages[0].endswith("…")


def test_set_embed(fake_bot) -> None:
    embed = be.set_embed(fake_bot, 1, 2, "en")

    assert "01.02" in (embed.description or "")


def test_get_embed(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(be, "_today", lambda: date(2026, 1, 1))
    user = SimpleNamespace(display_name="User", mention="@user")

    embed = be.get_embed(fake_bot, user, 1, 1, 2000, "en")  # ty: ignore[invalid-argument-type]

    assert embed.title is not None
    assert "User" in embed.title
    assert embed.description is not None
    assert "26" in embed.description


def test_list_embeds_none(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(be, "_today", lambda: date(2026, 1, 1))
    guild = SimpleNamespace(get_member=lambda _: None)

    with pytest.raises(AppError) as exc:
        be.list_embeds(fake_bot, guild, [SimpleNamespace(user_id=1)], "en")  # ty: ignore[invalid-argument-type]

    assert exc.value.key == "birthday_none_set"


def test_list_embeds(fake_bot, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(be, "_today", lambda: date(2026, 1, 1))
    guild = SimpleNamespace(get_member=lambda _: SimpleNamespace(mention="@user"))
    entries = [
        SimpleNamespace(user_id=1, day=2, month=1, year=2000),
        SimpleNamespace(user_id=2, day=1, month=1, year=None),
    ]

    pages = be.list_embeds(fake_bot, guild, entries, "en")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

    assert len(pages) == 1
    assert pages[0].description is not None
    assert pages[0].description.index("@user") < pages[0].description.rindex("@user")


def test_notify_embed_with_member(fake_bot) -> None:
    member = SimpleNamespace(display_name="User")

    embed = be.notify_embed(fake_bot, member, 1, 26, "en")  # ty: ignore[invalid-argument-type]

    assert "User" in (embed.description or "")
    assert "26" in (embed.description or "")


def test_notify_embed_without_member(fake_bot) -> None:
    embed = be.notify_embed(fake_bot, None, 1, None, "en")

    assert "<@1>" in (embed.description or "")


def test_notify_embed_uses_translator(translator: Translator) -> None:
    assert translator.translate("commands.birthday.notify.title", "en")
