from __future__ import annotations

import calendar
from datetime import date


def calc_personal_conflict_date(start_date: date) -> date:
    """
    個人単位の抵触日（派遣開始日から3年後の前日）を算出する。
    例: 2026-12-01 -> 2029-11-30
    """
    target_year = start_date.year + 3
    last_day = calendar.monthrange(target_year, start_date.month)[1]
    three_years_later = date(target_year, start_date.month, min(start_date.day, last_day))
    return date.fromordinal(three_years_later.toordinal() - 1)


def resolve_personal_conflict_date(
    *,
    start_date: date,
    current_conflict_date: date | None,
    previous_client_id: int | None,
    new_client_id: int | None,
    previous_org_unit: str | None,
    new_org_unit: str | None,
    is_indefinite_employment: bool = False,
    is_age_60_plus: bool = False,
    is_exempt_work: bool = False,
) -> tuple[date | None, str]:
    """
    派遣先・組織単位の異動と法定例外を考慮して、適用すべき個人単位抵触日と理由を返す。
    """
    if is_indefinite_employment or is_age_60_plus or is_exempt_work:
        return None, "例外適用（対象外）"

    prev_org = (previous_org_unit or "").strip()
    new_org = (new_org_unit or "").strip()

    if previous_client_id is None or new_client_id is None:
        return calc_personal_conflict_date(start_date), "初回算定"

    if previous_client_id != new_client_id:
        return calc_personal_conflict_date(start_date), "派遣先変更（リセット）"

    if prev_org != new_org:
        return calc_personal_conflict_date(start_date), "組織単位変更（リセット）"

    if current_conflict_date is not None:
        return current_conflict_date, "同一配属継続（維持）"

    return calc_personal_conflict_date(start_date), "再算定"