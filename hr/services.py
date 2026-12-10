from datetime import date
from django.db import transaction
from django.utils import timezone
from .models import Employee, PaidLeaveGrant, LeaveRequest, add_months


STATUTORY_TABLE = {
    5: [(6, 10.0), (18, 11.0), (30, 12.0), (42, 14.0), (54, 16.0), (66, 18.0), (78, 20.0)],
    4: [(6, 7.0), (18, 8.0), (30, 9.0), (42, 10.0), (54, 12.0), (66, 13.0), (78, 15.0)],
    3: [(6, 5.0), (18, 6.0), (30, 6.0), (42, 8.0), (54, 9.0), (66, 10.0), (78, 11.0)],
    2: [(6, 3.0), (18, 4.0), (30, 4.0), (42, 5.0), (54, 6.0), (66, 6.0), (78, 7.0)],
    1: [(6, 1.0), (18, 2.0), (30, 2.0), (42, 2.0), (54, 3.0), (66, 3.0), (78, 3.0)],
}


def _get_schedule(weekly_work_days: int):
    days = min(max(int(weekly_work_days or 5), 1), 5)
    return days, STATUTORY_TABLE.get(days, STATUTORY_TABLE[5])


@transaction.atomic
def recalculate_leave_usage(employee: Employee) -> None:
    if not employee:
        return

    grants = list(
        PaidLeaveGrant.objects.filter(employee=employee).order_by("grant_date", "id")
    )
    for grant in grants:
        grant.used_days = 0.0

    approved_requests = (
        LeaveRequest.objects.filter(employee=employee, status="approved")
        .order_by("target_date", "id")
    )

    for req in approved_requests:
        needed = round(float(req.days_needed), 2)

        for grant in grants:
            if needed <= 0:
                break
            if grant.grant_date <= req.target_date <= grant.expiry_date:
                available = round(
                    max(0.0, float(grant.granted_days or 0) - float(grant.used_days or 0)),
                    2,
                )
                consume = round(min(available, needed), 2)
                if consume > 0:
                    grant.used_days = round(float(grant.used_days or 0) + consume, 2)
                    needed = round(needed - consume, 2)

        if needed > 0:
            for grant in grants:
                if needed <= 0:
                    break
                available = round(
                    max(0.0, float(grant.granted_days or 0) - float(grant.used_days or 0)),
                    2,
                )
                consume = round(min(available, needed), 2)
                if consume > 0:
                    grant.used_days = round(float(grant.used_days or 0) + consume, 2)
                    needed = round(needed - consume, 2)

    for grant in grants:
        grant.used_days = round(
            min(float(grant.granted_days or 0), float(grant.used_days or 0)),
            2,
        )
        grant.save(update_fields=["used_days"])


@transaction.atomic
def sync_statutory_paid_leave(employee: Employee, ref_date: date | None = None) -> None:
    if not employee or not employee.hire_date:
        return

    today = ref_date or timezone.localdate()
    days_key, schedule = _get_schedule(employee.weekly_work_days)

    for months_after_hire, granted_days in schedule:
        grant_date = add_months(employee.hire_date, months_after_hire)
        if grant_date <= today:
            expiry = add_months(grant_date, 24)
            note_text = f"入社{months_after_hire}ヶ月法定付与（週{days_key}日基準）"

            grant, created = PaidLeaveGrant.objects.get_or_create(
                employee=employee,
                grant_date=grant_date,
                defaults={
                    "expiry_date": expiry,
                    "granted_days": float(granted_days),
                    "used_days": 0.0,
                    "note": note_text,
                },
            )
            if not created:
                update_fields = []
                if grant.expiry_date != expiry:
                    grant.expiry_date = expiry
                    update_fields.append("expiry_date")
                if float(grant.granted_days or 0) != float(granted_days):
                    grant.granted_days = float(granted_days)
                    update_fields.append("granted_days")
                if not grant.note:
                    grant.note = note_text
                    update_fields.append("note")
                if update_fields:
                    grant.save(update_fields=update_fields)

    recalculate_leave_usage(employee)