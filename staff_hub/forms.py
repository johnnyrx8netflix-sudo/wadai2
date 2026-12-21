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


class ClientCompanyForm(forms.ModelForm):
    class Meta:
        model = ClientCompany
        fields = [
            "name",
            "address",
            "contact_name",
            "phone",
            "memo",
            "representative_name",
            "client_manager_dept",
            "client_manager_name",
            "client_manager_tel",
            "commander_dept",
            "commander_name",
            "commander_tel",
            "complaint_client_contact",
            "complaint_agency_contact",
            "workplace_name",
            "workplace_address",
            "conflict_date",
            "job_description",
            "contract_start_date",
            "contract_end_date",
            "work_days_hours",
            "overtime_rule",
            "safety_measures",
            "welfare_facilities",
            "hourly_rate",
            "overtime_rate_rule",
            "billing_terms",
            "closing_day",
            "payment_day",
            "contract_notes",
        ]


class ClientDepartmentForm(forms.ModelForm):
    class Meta:
        model = ClientDepartment
        fields = [
            "client",
            "name",
            "workplace_name",
            "workplace_address",
            "phone",
            "job_description",
            "contract_start_date",
            "contract_end_date",
            "conflict_date",
            "personal_conflict_date",
            "shift_1_time",
            "shift_2_time",
            "shift_3_time",
            "break_morning",
            "break_noon",
            "break_evening",
            "is_active",
            "sort_order",
        ]
        widgets = {
            "contract_start_date": forms.DateInput(attrs={"type": "date"}),
            "contract_end_date": forms.DateInput(attrs={"type": "date"}),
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
            "hire_date": forms.DateInput(attrs={"type": "date"}),
            "birth_date": forms.DateInput(attrs={"type": "date"}),
            "personal_conflict_date": forms.DateInput(attrs={"type": "date"}),
            "shakai_hoken_date": forms.DateInput(attrs={"type": "date"}),
            "koyo_hoken_date": forms.DateInput(attrs={"type": "date"}),
            "residence_expiry": forms.DateInput(attrs={"type": "date"}),
            "shaken_expiry": forms.DateInput(attrs={"type": "date"}),
            "jibaiseki_expiry": forms.DateInput(attrs={"type": "date"}),
            "voluntary_insurance_expiry": forms.DateInput(attrs={"type": "date"}),
            "commute_km": forms.NumberInput(attrs={"step": "0.1", "min": "0", "placeholder": "例: 12.5"}),
            "my_number": forms.PasswordInput(render_value=True, attrs={"autocomplete": "off"}),
        }


class DocumentFileForm(forms.ModelForm):
    class Meta:
        model = DocumentFile
        fields = ["doc_kind", "upload", "expire_date"]
        widgets = {
            "expire_date": forms.DateInput(attrs={"type": "date"}),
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
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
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
            "pay_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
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