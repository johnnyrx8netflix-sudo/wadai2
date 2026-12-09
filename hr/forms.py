from django import forms
from .models import Employee, LeaveRequest, AdvancePayment, EmployeeDocument


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            "employee_code",
            "full_name",
            "kana_name",
            "birth_date",
            "phone",
            "nationality",
            "client_company",
            "hourly_wage",
            "hire_date",
            "status",
            "memo",
        ]
        widgets = {
            "employee_code": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "full_name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "kana_name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "birth_date": forms.DateInput(attrs={"class": "form-control", "type": "date", "autocomplete": "new-password"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "nationality": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "client_company": forms.TextInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "hourly_wage": forms.NumberInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
            "hire_date": forms.DateInput(attrs={"class": "form-control", "type": "date", "autocomplete": "new-password"}),
            "status": forms.Select(attrs={"class": "form-select", "autocomplete": "new-password"}),
            "memo": forms.Textarea(attrs={"class": "form-control", "rows": 3, "autocomplete": "new-password"}),
        }


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["target_date", "leave_type", "reason"]
        widgets = {
            "target_date": forms.DateInput(attrs={"class": "form-control", "type": "date", "autocomplete": "off"}),
            "leave_type": forms.Select(attrs={"class": "form-select", "autocomplete": "off"}),
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "任意", "autocomplete": "off"}),
        }


class AdvancePaymentForm(forms.ModelForm):
    class Meta:
        model = AdvancePayment
        fields = ["desired_date", "amount", "work_period_note"]
        widgets = {
            "desired_date": forms.DateInput(attrs={"class": "form-control", "type": "date", "autocomplete": "off"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "100", "autocomplete": "off"}),
            "work_period_note": forms.TextInput(attrs={"class": "form-control", "placeholder": "例：12/1〜12/8分", "autocomplete": "off"}),
        }


class EmployeeDocumentForm(forms.ModelForm):
    class Meta:
        model = EmployeeDocument
        fields = ["doc_type", "title", "file", "expiry_date"]
        widgets = {
            "doc_type": forms.Select(attrs={"class": "form-select", "autocomplete": "off"}),
            "title": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "expiry_date": forms.DateInput(attrs={"class": "form-control", "type": "date", "autocomplete": "off"}),
        }