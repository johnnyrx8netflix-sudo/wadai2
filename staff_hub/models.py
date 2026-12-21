from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from staff_hub.services.conflict_date import resolve_personal_conflict_date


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

    # --- 派遣先契約・明示書項目 ---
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
    shift_1_time = models.CharField("① 1直 就業時間", max_length=100, blank=True, default="")
    shift_2_time = models.CharField("② 2直 就業時間", max_length=100, blank=True, default="")
    shift_3_time = models.CharField("③ 3直 就業時間", max_length=100, blank=True, default="")
    break_morning = models.CharField("休憩（朝）", max_length=100, blank=True, default="")
    break_noon = models.CharField("休憩（昼）", max_length=100, blank=True, default="")
    break_evening = models.CharField("休憩（夕）", max_length=100, blank=True, default="")
    overtime_rule = models.CharField("時間外・休日労働の定め", max_length=200, blank=True, default="")
    safety_measures = models.TextField("安全・衛生に関する事項", blank=True, default="")
    welfare_facilities = models.CharField("福利厚生・便宜供与（食堂・更衣室等）", max_length=200, blank=True, default="")

    hourly_rate = models.CharField("派遣基本単価（時間単価等）", max_length=100, blank=True, default="")
    overtime_rate_rule = models.CharField("割増・交通費等の条件", max_length=200, blank=True, default="")
    billing_terms = models.CharField("締日・支払条件", max_length=150, blank=True, default="")
    closing_day = models.CharField("締日", max_length=30, blank=True, default="末日")
    payment_day = models.CharField("支払日", max_length=30, blank=True, default="翌月20日")
    contract_notes = models.TextField("契約特記事項・備考", blank=True, default="")

    def __str__(self):
        return self.name


class ClientDepartment(models.Model):
    client = models.ForeignKey(
        ClientCompany,
        on_delete=models.CASCADE,
        related_name="departments",
        verbose_name="派遣先会社",
    )
    name = models.CharField("部署・ライン名", max_length=150)
    workplace_name = models.CharField("就業場所名称（工場・棟）", max_length=200, blank=True, default="")
    workplace_address = models.CharField("就業場所所在地", max_length=255, blank=True, default="")
    phone = models.CharField("部署・現場電話番号", max_length=50, blank=True, default="")
    job_description = models.TextField("職種・業務内容", blank=True, default="")

    client_manager_dept = models.CharField("派遣先責任者 部署・役職", max_length=120, blank=True, default="")
    client_manager_name = models.CharField("派遣先責任者 氏名", max_length=120, blank=True, default="")
    client_manager_tel = models.CharField("派遣先責任者 連絡先", max_length=50, blank=True, default="")
    commander_dept = models.CharField("指揮命令者 部署・役職", max_length=120, blank=True, default="")
    commander_name = models.CharField("指揮命令者 氏名", max_length=120, blank=True, default="")
    commander_tel = models.CharField("指揮命令者 連絡先", max_length=50, blank=True, default="")
    complaint_contact = models.CharField("苦情申出先（派遣先）", max_length=200, blank=True, default="")
    complaint_phone = models.CharField("苦情申出先 電話", max_length=50, blank=True, default="")

    conflict_date = models.CharField("事業所単位 抵触日", max_length=100, blank=True, default="")
    personal_conflict_date = models.CharField("個人単位 抵触日", max_length=100, blank=True, default="")
    contract_start_date = models.DateField("個別契約期間（開始日）", null=True, blank=True)
    contract_end_date = models.DateField("個別契約期間（終了日）", null=True, blank=True)

    shift_1_time = models.CharField("① 1直 就業時間", max_length=100, blank=True, default="")
    shift_2_time = models.CharField("② 2直 就業時間", max_length=100, blank=True, default="")
    shift_3_time = models.CharField("③ 3直 就業時間", max_length=100, blank=True, default="")
    break_morning = models.CharField("休憩（朝）", max_length=100, blank=True, default="")
    break_noon = models.CharField("休憩（昼）", max_length=100, blank=True, default="")
    break_evening = models.CharField("休憩（夕）", max_length=100, blank=True, default="")

    is_active = models.BooleanField("有効", default=True)
    sort_order = models.PositiveIntegerField("表示順", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "派遣先部署"
        verbose_name_plural = "派遣先部署"

    def __str__(self):
        if self.job_description:
            return f"{self.client.name} / {self.name}（{self.job_description[:20]}）"
        return f"{self.client.name} / {self.name}"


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
    client_department = models.ForeignKey(
        ClientDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
        verbose_name="配属部署・職種",
    )
    personal_conflict_date = models.DateField("個人単位 抵触日", null=True, blank=True)
    is_indefinite_employment = models.BooleanField("無期雇用派遣（抵触日対象外）", default=False)
    is_age_60_plus = models.BooleanField("60歳以上（抵触日対象外）", default=False)
    is_exempt_work = models.BooleanField("政令業務等（抵触日対象外）", default=False)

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
    commute_km = models.DecimalField(
        "通勤距離（往復km）",
        max_digits=6,
        decimal_places=1,
        null=True,
        blank=True,
    )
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

    def save(self, *args, **kwargs):
        prev_client_id = None
        prev_dept_id = None
        prev_dept_name = ""
        is_create = self.pk is None

        if not is_create:
            prev = (
                Employee.objects.filter(pk=self.pk)
                .select_related("client_department")
                .values("client_company_id", "client_department_id", "client_department__name")
                .first()
            )
            if prev:
                prev_client_id = prev["client_company_id"]
                prev_dept_id = prev["client_department_id"]
                prev_dept_name = prev["client_department__name"] or ""

        new_client_id = self.client_company_id
        new_dept_id = self.client_department_id
        new_dept_name = self.client_department.name if self.client_department_id and self.client_department else ""

        start_ref = (
            self.client_department.contract_start_date
            if (self.client_department_id and self.client_department and self.client_department.contract_start_date)
            else self.hire_date
        )

        should_record_history = False
        reason = "初回算定"

        if is_create:
            if new_client_id is not None or self.personal_conflict_date is None:
                computed_date, reason = resolve_personal_conflict_date(
                    start_date=start_ref,
                    current_conflict_date=self.personal_conflict_date,
                    previous_client_id=None,
                    new_client_id=new_client_id,
                    previous_org_unit="",
                    new_org_unit=new_dept_name,
                    is_indefinite_employment=self.is_indefinite_employment,
                    is_age_60_plus=self.is_age_60_plus,
                    is_exempt_work=self.is_exempt_work,
                )
                if self.personal_conflict_date is None or new_client_id is not None:
                    self.personal_conflict_date = computed_date
                should_record_history = new_client_id is not None
        elif (prev_client_id, prev_dept_id) != (new_client_id, new_dept_id):
            computed_date, reason = resolve_personal_conflict_date(
                start_date=start_ref,
                current_conflict_date=self.personal_conflict_date,
                previous_client_id=prev_client_id,
                new_client_id=new_client_id,
                previous_org_unit=prev_dept_name,
                new_org_unit=new_dept_name,
                is_indefinite_employment=self.is_indefinite_employment,
                is_age_60_plus=self.is_age_60_plus,
                is_exempt_work=self.is_exempt_work,
            )
            self.personal_conflict_date = computed_date
            should_record_history = True

        super().save(*args, **kwargs)

        if should_record_history:
            end_ref = (
                self.client_department.contract_end_date
                if (self.client_department_id and self.client_department)
                else None
            )
            EmployeeAssignmentHistory.objects.create(
                employee=self,
                client=self.client_company,
                department=self.client_department,
                org_unit=new_dept_name,
                contract_start_date=start_ref,
                contract_end_date=end_ref,
                personal_conflict_date=self.personal_conflict_date,
                reset_reason=reason,
            )

    @property
    def commute_daily_allowance(self) -> int:
        if self.commute_km is None:
            return 0
        return int((Decimal(str(self.commute_km)) * Decimal("10")).quantize(Decimal("1")))

    def statutory_total_days(self, ref_date: date | None = None) -> Decimal:
        # 労働基準法の法定付与日数（週5日・週30時間以上基準）と時効2年（当年度＋前年度最大2年分保持）を反映した付与日数
        today = ref_date or date.today()
        if today < self.hire_date:
            return Decimal("0.0")

        months = (today.year - self.hire_date.year) * 12 + (today.month - self.hire_date.month)
        if today.day < self.hire_date.day:
            months -= 1

        if months < 6:
            prev_grant, curr_grant = Decimal("0.0"), Decimal("0.0")
        elif months < 18:
            prev_grant, curr_grant = Decimal("0.0"), Decimal("10.0")
        elif months < 30:
            prev_grant, curr_grant = Decimal("10.0"), Decimal("11.0")
        elif months < 42:
            prev_grant, curr_grant = Decimal("11.0"), Decimal("12.0")
        elif months < 54:
            prev_grant, curr_grant = Decimal("12.0"), Decimal("14.0")
        elif months < 66:
            prev_grant, curr_grant = Decimal("14.0"), Decimal("16.0")
        elif months < 78:
            prev_grant, curr_grant = Decimal("16.0"), Decimal("18.0")
        else:
            years_over = (months - 66) // 12
            prev_grant = Decimal("20.0") if years_over >= 1 else Decimal("18.0")
            curr_grant = Decimal("20.0")

        w = self.weekly_days or 5
        if w >= 5:
            scale = Decimal("1.0")
        elif w == 4:
            scale = Decimal("0.8")
        elif w == 3:
            scale = Decimal("0.6")
        elif w == 2:
            scale = Decimal("0.4")
        else:
            scale = Decimal("0.2")

        granted = ((prev_grant + curr_grant) * scale) + (self.leave_adjust or Decimal("0.0"))
        return max(Decimal("0.0"), granted).quantize(Decimal("0.1"))

    @property
    def remaining_leave_days(self) -> Decimal:
        used = max(Decimal("0.0"), self.leave_used or Decimal("0.0"))
        rem = self.statutory_total_days() - used
        return max(Decimal("0.0"), rem).quantize(Decimal("0.1"))


class EmployeeAssignmentHistory(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="assignment_histories",
        verbose_name="従業員",
    )
    client = models.ForeignKey(
        ClientCompany,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="派遣先会社",
    )
    department = models.ForeignKey(
        ClientDepartment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="配属部署",
    )
    org_unit = models.CharField("組織単位", max_length=150, blank=True, default="")
    contract_start_date = models.DateField("個別契約開始日", null=True, blank=True)
    contract_end_date = models.DateField("個別契約終了日", null=True, blank=True)
    personal_conflict_date = models.DateField("個人単位 抵触日", null=True, blank=True)
    reset_reason = models.CharField("判定理由", max_length=60, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "配属・抵触日履歴"
        verbose_name_plural = "配属・抵触日履歴"

    def __str__(self):
        client_name = self.client.name if self.client else "未配属"
        return f"{self.employee.name} - {client_name} ({self.reset_reason})"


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
    updated_at = models.DateTimeField(auto_now=True)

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