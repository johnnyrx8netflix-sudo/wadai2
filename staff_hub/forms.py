from datetime import date
from .advance_dates import is_non_working_day, next_advance_pay_date, shift_forward_to_business_day
from decimal import Decimal
from django import forms
from .models import (
    ClientCompany,
    Employee,
    DocumentFile,
    LeaveApplication,
    AdvanceApplication,
)


class ClientCompanyForm(forms.ModelForm):
    class Meta:
        model = ClientCompany
        fields = ["name", "address", "contact_name", "phone", "memo", "representative_name", "client_manager_dept", "client_manager_name", "client_manager_tel", "commander_dept", "commander_name", "commander_tel", "complaint_client_contact", "complaint_agency_contact", "workplace_name", "workplace_address", "conflict_date", "job_description", "contract_start_date", "contract_end_date", "work_days_hours", "overtime_rule", "safety_measures", "welfare_facilities", "hourly_rate", "overtime_rate_rule", "billing_terms", "contract_notes"]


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
            "shakai_hoken_date": forms.DateInput(attrs={"type": "date"}),
            "koyo_hoken_date": forms.DateInput(attrs={"type": "date"}),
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
        ("", "????????"),
        ("0.5", "AM"),
        ("0.5_pm", "PM"),
    ] + [(f"{i}.0", f"{i}?") for i in range(1, 41)]

    days = forms.ChoiceField(
        label="????",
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
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "???????"}),
        }

    def clean_days(self):
        val = str(self.cleaned_data.get("days") or "").strip()
        if not val:
            raise forms.ValidationError("??????????????")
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
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "\u4f8b\uff1a\u6025\u306a\u51fa\u8cbb\u306e\u305f\u3081"}),
        }

    def clean_pay_date(self):
        pay_date = self.cleaned_data.get("pay_date")
        today = date.today()
        if not pay_date:
            raise forms.ValidationError("\u5e0c\u671b\u65e5\u3092\u5165\u529b\u3057\u3066\u304f\u3060\u3055\u3044\u3002")
        if pay_date <= today:
            raise forms.ValidationError("\u5f53\u65e5\u4ee5\u524d\u306e\u65e5\u4ed8\u306f\u7533\u8acb\u3067\u304d\u307e\u305b\u3093\u3002")
        if pay_date.day != 10 and not is_non_working_day(shift_forward_to_business_day(date(pay_date.year, pay_date.month, 10))):
            pass
        # \u6bce\u670810\u65e5\u30d9\u30fc\u30b9\uff08\u571f\u65e5\u795d\u306f\u524d\u5012\u3057\uff09\u306e\u55b6\u696d\u65e5\u3068\u4e00\u7136\u3059\u308b\u304b\u78ba\u8a8d
        expected_tenth = shift_forward_to_business_day(date(pay_date.year, pay_date.month, 10))
        if is_non_working_day(pay_date) or pay_date != expected_tenth:
            raise forms.ValidationError(
                "\u524d\u6255\u3044\u5e0c\u671b\u65e5\u306f\u6bce\u670810\u65e5\uff08\u571f\u65e5\u30fb\u795d\u65e5\u306f\u524d\u5012\u3057\uff09\u306e\u55b6\u696d\u65e5\u3092\u6307\u5b9a\u3057\u3066\u304f\u3060\u3055\u3044\u3002"
            )
        return pay_date

class PinInputForm(forms.Form):
    pin = forms.CharField(
        label="暗証番号",
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "off"}),
    )
