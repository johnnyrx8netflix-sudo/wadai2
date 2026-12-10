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
            "weekly_work_days",
            "hire_date",
            "status",
            "memo",
        ]
        widgets = {
            "employee_code": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "full_name": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "kana_name": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "birth_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date", "autocomplete": "new-password"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "nationality": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "client_company": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "new-password"}
            ),
            "hourly_wage": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "1", "autocomplete": "new-password"}
            ),
            "weekly_work_days": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "max": "7", "step": "1", "autocomplete": "new-password"}
            ),
            "hire_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date", "autocomplete": "new-password"}
            ),
            "status": forms.Select(
                attrs={"class": "form-select", "autocomplete": "new-password"}
            ),
            "memo": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "autocomplete": "new-password"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "weekly_work_days" not in self._meta.model._meta._forward_fields_map:
            self.fields.pop("weekly_work_days", None)
        elif not self.instance.pk and not self.initial.get("weekly_work_days"):
            self.fields["weekly_work_days"].initial = 5


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["target_date", "leave_type", "reason"]
        widgets = {
            "target_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date", "autocomplete": "off"}
            ),
            "leave_type": forms.Select(
                attrs={"class": "form-select", "autocomplete": "off"}
            ),
            "reason": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "任意", "autocomplete": "off"}
            ),
        }


class AdvancePaymentForm(forms.ModelForm):
    class Meta:
        model = AdvancePayment
        fields = ["desired_date", "amount", "work_period_note"]
        widgets = {
            "desired_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date", "autocomplete": "off"}
            ),
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "5000", "autocomplete": "off"}
            ),
            "work_period_note": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "例：12/1〜12/8分", "autocomplete": "off"}
            ),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is None:
            raise forms.ValidationError("前払い金額を入力してください。")
        amount_int = int(amount)
        if amount_int < 0:
            raise forms.ValidationError("前払い金額は0円以上で入力してください。")
        if amount_int % 5000 != 0:
            raise forms.ValidationError("前払い金額は5,000円単位で入力してください。")
        return amount_int


class EmployeeDocumentForm(forms.ModelForm):
    class Meta:
        model = EmployeeDocument
        fields = ["doc_type", "title", "file", "expiry_date"]
        widgets = {
            "doc_type": forms.Select(
                attrs={"class": "form-select", "autocomplete": "off"}
            ),
            "title": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "off"}
            ),
            "file": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
            "expiry_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date", "autocomplete": "off"}
            ),
        }