from django.utils import timezone
from datetime import date
from decimal import Decimal
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.db import models


def validate_advance_amount(value):
    if value is None or value < 5000 or value > 200000 or value % 5000 != 0:
        raise ValidationError("5,000円単位で5,000円〜200,000円の範囲で選択してください。")


class ClientCompany(models.Model):
    name = models.CharField("派遣先会社名", max_length=200)
    address = models.CharField("所在地", max_length=255, blank=True)
    contact_name = models.CharField("担当者", max_length=100, blank=True)
    phone = models.CharField("電話番号", max_length=50, blank=True)
    memo = models.TextField("メモ", blank=True)

    class Meta:
        ordering = ["name"]

    # --- ???????????????? ---
    representative_name = models.CharField("派遣先代表者", max_length=120, blank=True, default="")
    client_manager_dept = models.CharField("派遣先責任者 部署・役職", max_length=120, blank=True, default="")
    client_manager_name = models.CharField("派遣先責任者 氏名", max_length=120, blank=True, default="")
    client_manager_tel = models.CharField("派遣先責任者 連絡先", max_length=50, blank=True, default="")

    commander_dept = models.CharField("指揮命令者 部署・役職", max_length=120, blank=True, default="")
    commander_name = models.CharField("指揮命令者 氏名", max_length=120, blank=True, default="")
    commander_tel = models.CharField("指揮命令者 連絡先", max_length=50, blank=True, default="")

    complaint_client_contact = models.CharField("苦情申出先（派遣先）", max_length=200, blank=True, default="")
    complaint_agency_contact = models.CharField("苦情申出先（派遣元）", max_length=200, blank=True, default="")

    workplace_name = models.CharField("就業場所（事業所・工場名）", max_length=150, blank=True, default="")
    workplace_address = models.CharField("就業場所 所在地", max_length=255, blank=True, default="")
    conflict_date = models.CharField("抵触日（事業所単位・個人単位）", max_length=100, blank=True, default="")

    job_description = models.TextField("業務内容", blank=True, default="")
    contract_start_date = models.CharField("契約期間（開始日）", max_length=50, blank=True, default="")
    contract_end_date = models.CharField("契約期間（終了日）", max_length=50, blank=True, default="")
    work_days_hours = models.CharField("就業日・就業時間・休憩", max_length=200, blank=True, default="")
    overtime_rule = models.CharField("時間外・休日労働の定め", max_length=200, blank=True, default="")
    safety_measures = models.TextField("安全・衛生に関する事項", blank=True, default="")
    welfare_facilities = models.CharField("福利厚生・便宜供与（食堂・更衣室等）", max_length=200, blank=True, default="")

    hourly_rate = models.CharField("派遣基本単価（時間単価等）", max_length=100, blank=True, default="")
    overtime_rate_rule = models.CharField("割増・交通費等の条件", max_length=200, blank=True, default="")
    billing_terms = models.CharField("締日・支払条件", max_length=150, blank=True, default="")
    contract_notes = models.TextField("契約特記事項・備考", blank=True, default="")

    def __str__(self):
        return self.name


class Employee(models.Model):
    STATUS_CHOICES = [
        ("active", "在籍"),
        ("retired", "退社"),
    ]

    employee_no = models.CharField("社員番号", max_length=30, unique=True)
    name = models.CharField("氏名", max_length=120)
    furigana = models.CharField("フリガナ", max_length=120, blank=True)
    status = models.CharField("在籍状況", max_length=20, choices=STATUS_CHOICES, default="active")
    hire_date = models.DateField("入社日")
    quit_date = models.DateField("退社日", null=True, blank=True)

    client_company = models.ForeignKey(
        ClientCompany,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
        verbose_name="派遣先会社",
    )

    birth_date = models.DateField("生年月日", null=True, blank=True)
    phone = models.CharField("電話番号", max_length=50, blank=True)
    email = models.EmailField("メール", blank=True)
    postal_code = models.CharField("郵便番号", max_length=20, blank=True)
    address = models.CharField("住所", max_length=255, blank=True)

    shakai_hoken = models.BooleanField("社会保険（健保・厚年）加入", default=False)
    shakai_hoken_date = models.DateField("社会保険 資格取得日", null=True, blank=True)
    koyo_hoken = models.BooleanField("雇用保険 加入", default=False)
    koyo_hoken_date = models.DateField("雇用保険 資格取得日", null=True, blank=True)
    koyo_hoken_no = models.CharField("雇用保険被保険者番号", max_length=30, blank=True)

    weekly_days = models.PositiveSmallIntegerField("週所定労働日数", default=5)
    leave_used = models.DecimalField("有給消化日数", max_digits=5, decimal_places=1, default=Decimal("0.0"))
    leave_adjust = models.DecimalField("有給付与日数 調整", max_digits=5, decimal_places=1, default=Decimal("0.0"))

    my_number = models.CharField("マイナンバー", max_length=20, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    commute_method = models.CharField("通勤方法", max_length=50, blank=True, default="")
    bank_name = models.CharField("金融機関名", max_length=120, blank=True, default="")
    bank_branch = models.CharField("支店名", max_length=120, blank=True, default="")
    bank_account_type = models.CharField("口座種別", max_length=30, blank=True, default="")
    bank_account_number = models.CharField("口座番号", max_length=50, blank=True, default="")
    bank_account_holder = models.CharField("口座名義人", max_length=120, blank=True, default="")
    nationality = models.CharField("国籍", max_length=80, blank=True, default="日本")
    hourly_wage = models.PositiveIntegerField("時給", null=True, blank=True)
    residence_name_romaji = models.CharField("氏名（ローマ字）", max_length=150, blank=True, default="")
    residence_card_no = models.CharField("在留カード番号", max_length=50, blank=True, default="")
    residence_status = models.CharField("在留資格", max_length=100, blank=True, default="")
    residence_expiry = models.DateField("在留期間満了日", null=True, blank=True)
    shaken_no = models.CharField("車台番号 / 登録番号", max_length=100, blank=True, default="")
    shaken_expiry = models.DateField("車検有効期限", null=True, blank=True)
    jibaiseki_info = models.CharField("自賠責保険", max_length=150, blank=True, default="")
    jibaiseki_expiry = models.DateField("自賠責満了日", null=True, blank=True)
    voluntary_insurance_info = models.CharField("任意保険", max_length=150, blank=True, default="")
    voluntary_insurance_expiry = models.DateField("任意保険満了日", null=True, blank=True)
    class Meta:
        ordering = ["employee_no", "id"]

    def __str__(self):
        return f"{self.name} ({self.employee_no})"

    def statutory_total_days(self, ref_date: date | None = None) -> Decimal:
        today = ref_date or date.today()
        if today < self.hire_date:
            return Decimal("0.0")

        months = (today.year - self.hire_date.year) * 12 + (today.month - self.hire_date.month)
        if today.day < self.hire_date.day:
            months -= 1

        if months < 6:
            base = Decimal("0.0")
        elif months < 18:
            base = Decimal("10.0")
        elif months < 30:
            base = Decimal("21.0")
        elif months < 42:
            base = Decimal("33.0")
        elif months < 54:
            base = Decimal("47.0")
        elif months < 66:
            base = Decimal("63.0")
        elif months < 78:
            base = Decimal("81.0")
        else:
            years_over = (months - 66) // 12
            base = Decimal("81.0") + Decimal(max(1, years_over)) * Decimal("20.0")

        scale_map = {
            5: Decimal("1.0"),
            4: Decimal("0.7"),
            3: Decimal("0.5"),
            2: Decimal("0.3"),
            1: Decimal("0.15"),
        }
        scale = scale_map.get(self.weekly_days, Decimal("1.0"))
        return (base * scale + self.leave_adjust).quantize(Decimal("0.1"))

    @property
    def remaining_leave_days(self) -> Decimal:
        return (self.statutory_total_days() - self.leave_used).quantize(Decimal("0.1"))


class DocumentFile(models.Model):
    DOC_KIND_CHOICES = [
        ("residence", "在留カード"),
        ("license", "運転免許証"),
        ("other", "その他書類"),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="docs")
    doc_kind = models.CharField("書類種別", max_length=20, choices=DOC_KIND_CHOICES)
    upload = models.FileField("ファイル", upload_to="docs/%Y/%m/")
    expire_date = models.DateField("有効期限", null=True, blank=True)
    updated_at = models.DateTimeField("更新日時", auto_now=True)

    class Meta:
        ordering = ["doc_kind"]


class LeaveApplication(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leave_apps")
    start_date = models.DateField("開始日")
    end_date = models.DateField("終了日")
    days = models.DecimalField("取得日数", max_digits=4, decimal_places=1, default=Decimal("1.0"))
    reason = models.CharField("理由", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


    APPROVAL_CHOICES = [
        ("pending", "未承認"),
        ("approved", "承認済み"),
    ]
    status = models.CharField("承認状況", max_length=20, choices=APPROVAL_CHOICES, default="pending")
    approved_at = models.DateTimeField("承認日時", null=True, blank=True)

class AdvanceApplication(models.Model):
    AMOUNT_CHOICES = [(v, f"{v:,}円") for v in range(5000, 205000, 5000)]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="advance_apps")
    amount = models.PositiveIntegerField("申請金額", choices=AMOUNT_CHOICES, validators=[validate_advance_amount])
    pay_date = models.DateField("希望日", default=date.today)
    reason = models.CharField("理由", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


    APPROVAL_CHOICES = [
        ("pending", "未承認"),
        ("approved", "承認済み"),
    ]
    status = models.CharField("承認状況", max_length=20, choices=APPROVAL_CHOICES, default="pending")
    approved_at = models.DateTimeField("承認日時", null=True, blank=True)

class AdminPin(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="admin_pin")
    pin_hash = models.CharField("暗証番号ハッシュ", max_length=255)

    def set_pin(self, raw_pin: str):
        self.pin_hash = make_password(raw_pin)

    def verify_pin(self, raw_pin: str) -> bool:
        return check_password(raw_pin, self.pin_hash)
