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
            "weekly_work_days",
            "status",
            "memo",
        ]
        widgets = {
            "birth_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "hire_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "memo": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = field.widget.attrs.get("class", "")
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = f"{css} form-select".strip()
            elif "form-control" not in css:
                field.widget.attrs["class"] = f"{css} form-control".strip()


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["target_date", "leave_type", "reason"]
        widgets = {
            "target_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "leave_type": forms.Select(attrs={"class": "form-select"}),
            "reason": forms.TextInput(attrs={"class": "form-control"}),
        }


class AdvancePaymentForm(forms.ModelForm):
    class Meta:
        model = AdvancePayment
        fields = ["desired_date", "amount", "work_period_note"]
        widgets = {
            "desired_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "amount": forms.NumberInput(attrs={"class": "form-control"}),
            "work_period_note": forms.TextInput(attrs={"class": "form-control"}),
        }


class EmployeeDocumentForm(forms.ModelForm):
    class Meta:
        model = EmployeeDocument
        fields = ["doc_type", "title", "file", "expiry_date"]
        widgets = {
            "doc_type": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "expiry_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }