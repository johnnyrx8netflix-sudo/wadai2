from datetime import date, timedelta
from django.db import models
from django.utils import timezone


def add_months(d: date, months: int) -> date:
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    next_month_first = date(year + (month // 12), (month % 12) + 1, 1)
    last_day = (next_month_first - timedelta(days=1)).day
    day = min(d.day, last_day)
    return date(year, month, day)


class Employee(models.Model):
    STATUS_CHOICES = [
        ("active", "稼働中"),
        ("leave", "休職中"),
        ("retired", "退職"),
    ]
    WEEKLY_DAYS_CHOICES = [
        (5, "週5日以上（フルタイム）"),
        (4, "週4日"),
        (3, "週3日"),
        (2, "週2日"),
        (1, "週1日"),
    ]

    employee_code = models.CharField("社員番号", max_length=30, unique=True)
    full_name = models.CharField("氏名", max_length=100)
    kana_name = models.CharField("ふりがな", max_length=100, blank=True)
    birth_date = models.DateField("生年月日", null=True, blank=True)
    phone = models.CharField("電話番号", max_length=30, blank=True)
    nationality = models.CharField("国籍", max_length=50, blank=True)
    client_company = models.CharField("派遣先企業", max_length=120, blank=True)
    hourly_wage = models.PositiveIntegerField("時給（円）", default=0)
    hire_date = models.DateField("入社日（有給起算日）")
    weekly_work_days = models.PositiveSmallIntegerField(
        "週所定労働日数", choices=WEEKLY_DAYS_CHOICES, default=5
    )
    status = models.CharField(
        "在籍状況", max_length=20, choices=STATUS_CHOICES, default="active"
    )
    memo = models.TextField("メモ", blank=True)
    created_at = models.DateTimeField("登録日時", auto_now_add=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        ordering = ["employee_code"]

    def __str__(self):
        return f"{self.employee_code} - {self.full_name}"

    @property
    def remaining_paid_leave(self):
        today = timezone.localdate()
        total = self.leave_grants.filter(expires_at__gte=today).aggregate(
            models.Sum("remaining_days")
        )["remaining_days__sum"]
        return total or 0


class PaidLeaveGrant(models.Model):
    GRANT_TYPE_CHOICES = [
        ("statutory", "法定付与"),
        ("manual", "手動調整・特別付与"),
    ]

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="leave_grants"
    )
    grant_date = models.DateField("付与日")
    grant_type = models.CharField(
        "付与区分", max_length=20, choices=GRANT_TYPE_CHOICES, default="statutory"
    )
    granted_days = models.PositiveIntegerField("付与日数")
    remaining_days = models.PositiveIntegerField("残日数")
    expires_at = models.DateField("有効期限")
    note = models.CharField("備考", max_length=200, blank=True)
    created_at = models.DateTimeField("作成日時", auto_now_add=True)

    class Meta:
        ordering = ["-grant_date"]

    def __str__(self):
        return f"{self.employee.full_name} ({self.grant_date}: 残{self.remaining_days}日)"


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
        Employee, on_delete=models.CASCADE, related_name="leave_requests"
    )
    target_date = models.DateField("取得希望日")
    leave_type = models.CharField(
        "区分", max_length=10, choices=LEAVE_TYPE_CHOICES, default="full"
    )
    days_count = models.PositiveIntegerField("消化日数", default=1)
    reason = models.CharField("理由", max_length=200, blank=True)
    status = models.CharField(
        "ステータス", max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    reviewed_by = models.CharField("処理者", max_length=100, blank=True)
    reviewed_at = models.DateTimeField("処理日時", null=True, blank=True)
    created_at = models.DateTimeField("申請日時", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.full_name} - {self.target_date} ({self.get_status_display()})"


class AdvancePayment(models.Model):
    STATUS_CHOICES = [
        ("pending", "申請中"),
        ("approved", "承認済（振込待ち）"),
        ("paid", "振込完了"),
        ("rejected", "却下"),
    ]

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="advance_payments"
    )
    desired_date = models.DateField("希望振込日")
    amount = models.PositiveIntegerField("申請金額（円）")
    work_period_note = models.CharField("対象稼働期間・メモ", max_length=200, blank=True)
    status = models.CharField(
        "ステータス", max_length=20, choices=STATUS_CHOICES, default="pending"
    )
    processed_at = models.DateTimeField("処理日時", null=True, blank=True)
    created_at = models.DateTimeField("申請日時", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.employee.full_name} - {self.amount}円 ({self.get_status_display()})"


class EmployeeDocument(models.Model):
    DOC_TYPE_CHOICES = [
        ("contract", "雇用契約書・通知書"),
        ("id_card", "本人確認書類"),
        ("bank", "口座情報"),
        ("other", "その他書類"),
    ]

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="documents"
    )
    doc_type = models.CharField(
        "書類種別", max_length=20, choices=DOC_TYPE_CHOICES, default="other"
    )
    title = models.CharField("書類名", max_length=150)
    file = models.FileField("ファイル", upload_to="employee_docs/%Y/%m/")
    expiry_date = models.DateField("有効期限・提出日", null=True, blank=True)
    uploaded_at = models.DateTimeField("アップロード日時", auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.employee.full_name} - {self.title}"