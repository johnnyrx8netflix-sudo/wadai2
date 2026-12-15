from datetime import date, timedelta

try:
    import jpholiday as _jpholiday
except ImportError:
    _jpholiday = None


def _fixed_jp_holiday(d: date) -> bool:
    # \u4e3b\u8981\u306a\u56fa\u5b9a\u795d\u65e5\u306e\u30d5\u30a9\u30fc\u30eb\u30d0\u30c3\u30af
    fixed = {
        (1, 1),   # \u5143\u65e6
        (2, 11),  # \u5efa\u56fd\u8a18\u5ff5\u306e\u65e5
        (2, 23),  # \u5929\u7687\u8a95\u751f\u65e5
        (4, 29),  # \u662d\u548c\u306e\u65e5
        (5, 3),   # \u61b2\u6cd5\u8a18\u5ff5\u65e5
        (5, 4),   # \u307f\u3069\u308a\u306e\u65e5
        (5, 5),   # \u3053\u3069\u3082\u306e\u56e5
        (8, 11),  # \u5c71\u306e\u65e5
        (11, 3),  # \u6587\u5316\u306e\u65e5
        (11, 23), # \u52e4\u52b4\u611f\u8b1d\u306e\u65e5
    }
    return (d.month, d.day) in fixed


def is_jp_holiday(d: date) -> bool:
    if _jpholiday is not None:
        return bool(_jpholiday.is_holiday(d))
    return _fixed_jp_holiday(d)


def is_non_working_day(d: date) -> bool:
    # \u571f\u65e5(5, 6)\u307e\u305f\u306f\u795d\u65e5
    return d.weekday() >= 5 or is_jp_holiday(d)


def shift_forward_to_business_day(d: date) -> date:
    # \u571f\u65e5\u30fb\u795d\u65e5\u306a\u3089\u524d\u5012\u3057\uff08\u524d\u65e5\u3078\u623b\u3059\uff09
    cur = d
    while is_non_working_day(cur):
        cur = cur - timedelta(days=1)
    return cur


def _add_months(year: int, month: int, delta_months: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta_months
    y = total // 12
    m = (total % 12) + 1
    return y, m


def next_advance_pay_date(today: date | None = None) -> date:
    base = today or date.today()
    # \u4eca\u6708\u306e10\u65e5\u304b\u3089\u78ba\u5b9a\u3057\u3001\u5f53\u65e5\u4ee5\u524d\uff08<= base\uff09\u306a\u3089\u7fcc\u6708\u4ee5\u964d\u306e10\u65e5\u3067\u63a2\u7d22
    for offset in range(0, 14):
        y, m = _add_months(base.year, base.month, offset)
        tenth = date(y, m, 10)
        candidate = shift_forward_to_business_day(tenth)
        if candidate > base:
            return candidate
    tenth = date(base.year, base.month, 10)
    return shift_forward_to_business_day(tenth)
