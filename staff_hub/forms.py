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
    class Meta:
        model = LeaveApplication
        fields = ["start_date", "end_date", "days", "reason"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class AdvanceApplicationForm(forms.ModelForm):
    class Meta:
        model = AdvanceApplication
        fields = ["amount", "pay_date", "reason"]
        widgets = {
            "pay_date": forms.DateInput(attrs={"type": "date"}),
        }


class PinInputForm(forms.Form):
    pin = forms.CharField(
        label="暗証番号",
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "off"}),
    )
