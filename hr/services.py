from django.utils import timezone
from .models import PaidLeaveGrant, add_months


STATUTORY_TABLE = {
    5: [(6, 10), (18, 11), (30, 12), (42, 14), (54, 16), (66, 18), (78, 20)],
    4: [(6, 7), (18, 8), (30, 9), (42, 10), (54, 12), (66, 13), (78, 15)],
    3: [(6, 5), (18, 6), (30, 6), (42, 8), (54, 9), (66, 10), (78, 11)],
    2: [(6, 3), (18, 4), (30, 4), (42, 5), (54, 6), (66, 6), (78, 7)],
    1: [(6, 1), (18, 2), (30, 2), (42, 2), (54, 3), (66, 3), (78, 3)],
}


def sync_statutory_paid_leave(employee):
    today = timezone.localdate()
    days_key = min(max(int(employee.weekly_work_days or 5), 1), 5)
    schedule = STATUTORY_TABLE.get(days_key, STATUTORY_TABLE[5])

    for months_after_hire, granted_days in schedule:
        grant_date = add_months(employee.hire_date, months_after_hire)
        if grant_date <= today:
            expires_at = add_months(grant_date, 24)
            grant, created = PaidLeaveGrant.objects.get_or_create(
                employee=employee,
                grant_date=grant_date,
                grant_type="statutory",
                defaults={
                    "granted_days": granted_days,
                    "remaining_days": granted_days,
                    "expires_at": expires_at,
                    "note": f"入社{months_after_hire}ヶ月法定付与（週{days_key}日基準）",
                },
            )
            if not created:
                grant.granted_days = granted_days
                grant.expires_at = expires_at
                if grant.remaining_days > granted_days:
                    grant.remaining_days = granted_days
                grant.save()


def consume_paid_leave(employee, days_to_consume):
    today = timezone.localdate()
    remaining_needed = int(days_to_consume)
    grants = employee.leave_grants.filter(
        expires_at__gte=today, remaining_days__gt=0
    ).order_by("grant_date")

    for grant in grants:
        if remaining_needed <= 0:
            break
        used = min(grant.remaining_days, remaining_needed)
        grant.remaining_days -= used
        grant.save()
        remaining_needed -= used