from datetime import date
import calendar
from django.db import models
from django.utils import timezone


def add_months(base_date: date, months: int) -> date:
    month_index = (base_date.year * 12 + (base_date.month - 1)) + months
    year = month_index // 12
    month = (month_index % 12) + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(base_date.day, last_day)
    return date(year, month, day)


class Employee(models.Model):
    STATUS_CHOICES = [
        ("active", "在籍中"),
        ("leave", "休職中"),
        ("retired", "退職済"),
    ]

    employee_code = models.CharField("社員コード", max_length=30, unique=True)
    full_name = models.CharField("氏名", max_length=100)
    kana_name = models.CharField("カナ氏名", max_length=100, blank=True, default="")
    birth_date = models.DateField("生年月日", null=True, blank=True)
    phone = models.CharField("電話番号", max_length=30, blank=True, default="")
    nationality = models.CharField("国籍", max_length=50, blank=True, default="")
    client_company = models.CharField("派遣先・勤務先", max_length=120, blank=True, default="")
    hourly_wage = models.IntegerField("時給", default=0)
    hire_date = models.DateField("入社日")
    weekly_work_days = models.PositiveSmallIntegerField("週所定労働日数", default=5)
    status = models.CharField("在籍ステータス", max_length=20, choices=STATUS_CHOICES, default="active")
    memo = models.TextField("メモ・備考", blank=True, default="")
    created_at = models.DateTimeField("作成日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        ordering = ["employee_code", "id"]
        verbose_name = "スタッフ"
        verbose_name_plural = "スタッフ"

    @property
    def total_granted_leave(self) -> float:
        grants = self.leave_grants.all()
        return round(sum(float(g.granted_days or 0) for g in grants), 2)

    @property
    def used_paid_leave(self) -> float:
        grants = self.leave_grants.all()
        return round(sum(float(g.used_days or 0) for g in grants), 2)

    @property
    def remaining_paid_leave(self) -> float:
        today = timezone.localdate()
        grants = self.leave_grants.filter(expiry_date__gte=today)
        return round(sum(float(g.remaining_days) for g in grants), 2)

    def __str__(self):
        return f"{self.employee_code} {self.full_name}"


class PaidLeaveGrant(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="leave_grants",
        verbose_name="スタッフ",
    )
    grant_date = models.DateField("付与日")
    expiry_date = models.DateField("有効期限")
    granted_days = models.FloatField("付与日数", default=0)
    used_days = models.FloatField("消化日数", default=0)
    note = models.CharField("備考", max_length=200, blank=True, default="")
    created_at = models.DateTimeField("作成日時", auto_now_add=True)

    class Meta:
        ordering = ["-grant_date", "-id"]
        verbose_name = "有給付与"
        verbose_name_plural = "有給付与"

    @property
    def remaining_days(self) -> float:
        return round(max(0.0, float(self.granted_days or 0) - float(self.used_days or 0)), 2)

    def __str__(self):
        return f"{self.employee.full_name} ({self.grant_date})"


class LeaveRequest(models.Model):
    LEAVE_TYPE_CHOICES = [
        ("full", "全休"),
        ("am", "午前半休"),
        ("pm", "午後半休"),
    ]
    STATUS_CHOICES = [
        ("pending", "申請中"),
        ("approved", "承認済"),
        ("rejected", "却下"),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="leave_requests",
        verbose_name="スタッフ",
    )
    target_date = models.DateField("取得希望日")
    leave_type = models.CharField("種別", max_length=10, choices=LEAVE_TYPE_CHOICES, default="full")
    reason = models.CharField("理由", max_length=255, blank=True, default="")
    status = models.CharField("ステータス", max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField("申請日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "有給申請"
        verbose_name_plural = "有給申請"

    @property
    def days_needed(self) -> float:
        if self.leave_type in ("am", "pm"):
            return 0.5
        return 1.0

    def __str__(self):
        return f"{self.employee.full_name} - {self.target_date} ({self.get_status_display()})"


class AdvancePayment(models.Model):
    STATUS_CHOICES = [
        ("pending", "申請中"),
        ("approved", "承認済"),
        ("paid", "振込済"),
        ("rejected", "却下"),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="advance_payments",
        verbose_name="スタッフ",
    )
    desired_date = models.DateField("希望日")
    amount = models.IntegerField("申請金額")
    work_period_note = models.CharField("対象勤務期間メモ", max_length=200, blank=True, default="")
    status = models.CharField("ステータス", max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField("申請日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "前払い申請"
        verbose_name_plural = "前払い申請"

    def __str__(self):
        return f"{self.employee.full_name} - ¥{self.amount:,} ({self.get_status_display()})"


class EmployeeDocument(models.Model):
    DOC_TYPE_CHOICES = [
        ("residence_card", "在留カード"),
        ("drivers_license", "運転免許証"),
        ("contract", "雇用契約書・通知書"),
        ("other", "その他書類"),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="スタッフ",
    )
    doc_type = models.CharField("書類種別", max_length=30, choices=DOC_TYPE_CHOICES, default="other")
    title = models.CharField("書類名", max_length=150)
    file = models.FileField("ファイル", upload_to="employee_docs/%Y/%m/", blank=True, null=True)
    expiry_date = models.DateField("有効期限", null=True, blank=True)
    uploaded_at = models.DateTimeField("登録日時", auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at", "-id"]
        verbose_name = "スタッフ書類"
        verbose_name_plural = "スタッフ書類"

    def __str__(self):
        return f"{self.employee.full_name} - {self.title}"