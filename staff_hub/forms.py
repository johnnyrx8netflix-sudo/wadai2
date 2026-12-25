from datetime import date
from decimal import Decimal

from django import forms

from .advance_dates import is_non_working_day, shift_forward_to_business_day
from .models import (
    AdvanceApplication,
    ClientCompany,
    ClientDepartment,
    DocumentFile,
    Employee,
    LeaveApplication,
)


def _date_widget(**extra_attrs):
    attrs = {"type": "date"}
    attrs.update(extra_attrs)
    return forms.DateInput(format="%Y-%m-%d", attrs=attrs)


def _time_text_widget(placeholder="08:00"):
    return forms.TextInput(
        attrs={
            "type": "text",
            "inputmode": "numeric",
            "placeholder": placeholder,
            "class": "time-direct-input",
            "autocomplete": "off",
        }
    )


COMPANY_SHIFT_FIELDS = (
    "work_days",
    "shift_start",
    "shift_end",
    "break_1_start",
    "break_1_end",
    "break_2_start",
    "break_2_end",
    "break_3_start",
    "break_3_end",
)


class ClientCompanyForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        model_fields = {f.name for f in self._meta.model._meta.fields}

        _shift_labels = {
            "work_days": "????",
            "shift_start": "????????",
            "shift_end": "????????",
            "break_1_start": "???????",
            "break_1_end": "???????",
            "break_2_start": "???????",
            "break_2_end": "???????",
            "break_3_start": "???????",
            "break_3_end": "???????",
        }
        for fname in COMPANY_SHIFT_FIELDS:
            if fname in model_fields and fname not in self.fields:
                if fname == "work_days":
                    self.fields[fname] = forms.CharField(required=False, label=_shift_labels.get(fname, fname))
                else:
                    self.fields[fname] = forms.CharField(required=False, label=_shift_labels.get(fname, fname), widget=_time_text_widget())

    class Meta:
        model = ClientCompany
        fields = [
            # 1. 派遣先事業所
            "name",
            "postal_code",
            "address",
            "phone",
            # 15. 支払い方法 / 計算単位
            "payment_terms",
            "billing_unit_minutes",
            # 16. 派遣先責任者（会社共通）
            "client_manager_dept",
            "client_manager_role",
            "client_manager_name",
            "client_manager_tel",
            # 17. 派遣元責任者
            "recruiter_manager_dept",
            "recruiter_manager_role",
            "recruiter_manager_name",
            "recruiter_manager_tel",
            # 苦情の申出先
            "complaint_client_dept",
            "complaint_client_role",
            "complaint_client_name",
            "complaint_client_tel",
            "complaint_agency_role",
            "complaint_agency_name",
            "complaint_agency_tel",
        ]
        widgets = {
            "contract_signed_date": _date_widget(),
            "name": forms.TextInput(attrs={"placeholder": "例：株式会社レイズ・CWP"}),
            "postal_code": forms.TextInput(attrs={"id": "id_postal_code", "placeholder": "例：4313121"}),
            "address": forms.TextInput(attrs={"id": "id_address", "placeholder": "例：静岡県浜松市中央区..."}),
            "phone": forms.TextInput(attrs={"placeholder": "例：053-585-2623"}),
            "payment_terms": forms.TextInput(attrs={"placeholder": "例：毎月20日締め、翌月末日 支払い"}),
            "billing_unit_minutes": forms.NumberInput(attrs={"min": 1, "max": 60}),
            "complaint_agency_tel": forms.TextInput(attrs={"placeholder": "053-523-8100"}),
        }


class ClientDepartmentForm(forms.ModelForm):
    class Meta:
        model = ClientDepartment
        fields = [
            "client",
            # 2. 就業場所
            "name",
            "workplace_name",
            "workplace_address",
            "workplace_phone",
            "phone",
            # 6. 業務内容 / 8. 組織単位
            "job_description",
            "org_unit_name",
            "org_unit_head_role",
            # 9. 指揮命令者
            "commander_dept",
            "commander_role",
            "commander_name",
            "commander_tel",
            # 10. 派遣期間
            "contract_start_date",
            "contract_end_date",
            # 12. 就業時間及び休憩時間（1直〜3直）
            "shift_1_time",
            "shift_1_actual_hours",
            "shift_1_break_hours",
            "shift_1_break_bands",
            "shift_2_time",
            "shift_2_actual_hours",
            "shift_2_break_hours",
            "shift_2_break_bands",
            "shift_3_time",
            "shift_3_actual_hours",
            "shift_3_break_hours",
            "shift_3_break_bands",
            # 13. 就業日外労働及び就業時間外労働
            "overtime_enabled",
            "overtime_limit_text",
            "holiday_work_enabled",
            "holiday_work_limit_text",
            # 14. 派遣料金
            "rate_normal",
            "rate_night",
            "rate_overtime",
            "rate_over_60h",
            "rate_holiday",
            "is_active",
            "sort_order",
        ]
        widgets = {
            "contract_start_date": _date_widget(),
            "contract_end_date": _date_widget(),
            "job_description": forms.Textarea(attrs={"rows": 2}),
            "shift_1_time": _time_text_widget("08:00〜17:00"),
            "shift_2_time": _time_text_widget("20:00〜05:00"),
            "shift_3_time": _time_text_widget(""),
            "shift_1_break_bands": _time_text_widget("12:00〜12:50"),
            "shift_2_break_bands": _time_text_widget(""),
            "shift_3_break_bands": _time_text_widget(""),
        }


class EmployeeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "weekly_days" in self.fields:
            self.fields["weekly_days"].required = False
            if not self.fields["weekly_days"].initial:
                self.fields["weekly_days"].initial = 5
        if "leave_adjust" in self.fields:
            self.fields["leave_adjust"].required = False
            if self.fields["leave_adjust"].initial in (None, ""):
                self.fields["leave_adjust"].initial = Decimal("0.0")

    def clean_weekly_days(self):
        val = self.cleaned_data.get("weekly_days")
        return 5 if val in (None, "") else val

    def clean_leave_adjust(self):
        val = self.cleaned_data.get("leave_adjust")
        return Decimal("0.0") if val in (None, "") else val

    class Meta:
        model = Employee
        exclude = ["status", "quit_date", "leave_used", "created_at", "updated_at"]
        widgets = {
            "hire_date": _date_widget(),
            "birth_date": _date_widget(),
            "personal_conflict_date": _date_widget(),
            "shakai_hoken_date": _date_widget(),
            "koyo_hoken_date": _date_widget(),
            "residence_expiry": _date_widget(),
            "shaken_expiry": _date_widget(),
            "jibaiseki_expiry": _date_widget(),
            "voluntary_insurance_expiry": _date_widget(),
            "commute_km": forms.NumberInput(attrs={"step": "0.1", "min": "0", "placeholder": "例: 12.5"}),
            "my_number": forms.PasswordInput(render_value=True, attrs={"autocomplete": "off"}),
        }


class DocumentFileForm(forms.ModelForm):
    class Meta:
        model = DocumentFile
        fields = ["doc_kind", "upload", "expire_date"]
        widgets = {
            "expire_date": _date_widget(),
        }


class LeaveApplicationForm(forms.ModelForm):
    DAYS_CHOICES = [
        ("", "選択してください"),
        ("0.5", "AM"),
        ("0.5_pm", "PM"),
    ] + [(f"{i}.0", f"{i}日") for i in range(1, 41)]

    days = forms.ChoiceField(
        label="日数",
        choices=DAYS_CHOICES,
        required=True,
        widget=forms.Select(attrs={"class": "form-control", "id": "id_leave_days"}),
    )

    class Meta:
        model = LeaveApplication
        fields = ["start_date", "end_date", "days", "reason"]
        widgets = {
            "start_date": _date_widget(**{"class": "form-control"}),
            "end_date": _date_widget(**{"class": "form-control"}),
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "理由"}),
        }

    def clean_days(self):
        val = str(self.cleaned_data.get("days") or "").strip()
        if not val:
            raise forms.ValidationError("日数を指定してください。")
        if val in ("0.5", "0.5_pm"):
            return Decimal("0.5")
        return Decimal(val)


class AdvanceApplicationForm(forms.ModelForm):
    class Meta:
        model = AdvanceApplication
        fields = ["amount", "pay_date", "reason"]
        widgets = {
            "amount": forms.Select(attrs={"class": "form-control"}),
            "pay_date": _date_widget(**{"class": "form-control"}),
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "例：急な出費のため"}),
        }

    def clean_pay_date(self):
        pay_date = self.cleaned_data.get("pay_date")
        today = date.today()
        if not pay_date:
            raise forms.ValidationError("希望日を入力してください。")
        if pay_date <= today:
            raise forms.ValidationError("当日以前の日付は申請できません。")
        expected_tenth = shift_forward_to_business_day(date(pay_date.year, pay_date.month, 10))
        if is_non_working_day(pay_date) or pay_date != expected_tenth:
            raise forms.ValidationError(
                "前払い希望日は毎月10日（土日・祝日は前倒し）の営業日を指定してください。"
            )
        return pay_date


class PinInputForm(forms.Form):
    pin = forms.CharField(
        label="暗証番号",
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "off"}),
    )