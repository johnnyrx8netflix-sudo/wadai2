from decimal import Decimal
from django.db import models
from django.db.models import Sum


class Employee(models.Model):
    STATUS_CHOICES = [
        ("active", "在籍中"),
        ("leave", "休職中"),
        ("retired", "退職済"),
    ]

    employee_code = models.CharField("社員番号", max_length=20, unique=True)
    full_name = models.CharField("氏名", max_length=100)
    kana_name = models.CharField("フリガナ", max_length=100, blank=True)
    birth_date = models.DateField("生年月日", null=True, blank=True)
    phone = models.CharField("電話番号", max_length=30, blank=True)
    nationality = models.CharField("国籍", max_length=50, blank=True, default="日本")
    client_company = models.CharField("派遣先・勤務先", max_length=100, blank=True)
    hourly_wage = models.DecimalField("時給", max_digits=8, decimal_places=0, default=1200)
    hire_date = models.DateField("入社日", null=True, blank=True)
    weekly_work_days = models.PositiveSmallIntegerField("週所定労働日数", default=5)
    status = models.CharField("在籍ステータス", max_length=20, choices=STATUS_CHOICES, default="active")
    memo = models.TextField("メモ・備考", blank=True)
    created_at = models.DateTimeField("登録日時", auto_now_add=True)

    class Meta:
        ordering = ["employee_code", "id"]

    def __str__(self):
        return f"{self.employee_code} {self.full_name}"

    @property
    def total_granted_leave(self):
        total = self.paidleavegrant_set.aggregate(total=Sum("granted_days"))["total"]
        return total if total is not None else Decimal("0")

    @property
    def used_paid_leave(self):
        used = Decimal("0")
        for req in self.leaverequest_set.filter(status="approved"):
            if req.leave_type in ("half_am", "half_pm", "half"):
                used += Decimal("0.5")
            else:
                used += Decimal("1")
        return used

    @property
    def remaining_paid_leave(self):
        rem = self.total_granted_leave - self.used_paid_leave
        return rem if rem > 0 else Decimal("0")


class PaidLeaveGrant(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, verbose_name="従業員")
    grant_date = models.DateField("付与日")
    expiry_date = models.DateField("有効期限")
    granted_days = models.DecimalField("付与日数", max_digits=4, decimal_places=1)
    remaining_days = models.DecimalField("残日数", max_digits=4, decimal_places=1)

    class Meta:
        ordering = ["-grant_date", "-id"]

    def __str__(self):
        return f"{self.employee.full_name} ({self.grant_date}: {self.granted_days}日)"


class LeaveRequest(models.Model):
    LEAVE_TYPE_CHOICES = [
        ("full", "全休"),
        ("half_am", "午前半休"),
        ("half_pm", "午後半休"),
    ]
    STATUS_CHOICES = [
        ("pending", "申請中"),
        ("approved", "承認済"),
        ("rejected", "却下"),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, verbose_name="従業員")
    target_date = models.DateField("取得希望日")
    leave_type = models.CharField("区分", max_length=20, choices=LEAVE_TYPE_CHOICES, default="full")
    reason = models.CharField("理由", max_length=255, blank=True)
    status = models.CharField("ステータス", max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField("申請日時", auto_now_add=True)

    class Meta:
        ordering = ["-target_date", "-id"]

    def __str__(self):
        return f"{self.employee.full_name} {self.target_date} ({self.get_status_display()})"


class AdvancePayment(models.Model):
    STATUS_CHOICES = [
        ("pending", "申請中"),
        ("approved", "承認済（振込待ち）"),
        ("paid", "承認・振込済"),
        ("rejected", "却下"),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, verbose_name="従業員")
    desired_date = models.DateField("振込希望日")
    amount = models.DecimalField("希望金額（円）", max_digits=10, decimal_places=0)
    work_period_note = models.CharField("稼働期間・メモ", max_length=255, blank=True)
    status = models.CharField("ステータス", max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField("申請日時", auto_now_add=True)

    class Meta:
        ordering = ["-desired_date", "-id"]

    def __str__(self):
        return f"{self.employee.full_name} ¥{self.amount} ({self.get_status_display()})"


class EmployeeDocument(models.Model):
    DOC_TYPE_CHOICES = [
        ("contract", "雇用契約書"),
        ("residence", "在留カード"),
        ("license", "免許証・資格証"),
        ("other", "その他書類"),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, verbose_name="従業員")
    doc_type = models.CharField("書類種別", max_length=30, choices=DOC_TYPE_CHOICES, default="other")
    title = models.CharField("書類タイトル", max_length=120, blank=True)
    file = models.FileField("ファイル", upload_to="employee_docs/")
    expiry_date = models.DateField("有効期限", null=True, blank=True)
    uploaded_at = models.DateTimeField("登録日時", auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at", "-id"]

    def __str__(self):
        return f"{self.employee.full_name} - {self.title or self.file.name}"
    import calendar
from datetime import date


def add_months(d: date, months: int) -> date:
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(d.day, last_day)
    return date(year, month, day)