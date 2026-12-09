from django.contrib import admin
from .models import Employee, PaidLeaveGrant, LeaveRequest, AdvancePayment, EmployeeDocument


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_code",
        "full_name",
        "client_company",
        "hourly_wage",
        "weekly_work_days",
        "status",
    )
    list_filter = ("status", "weekly_work_days")
    search_fields = ("employee_code", "full_name", "kana_name", "client_company", "phone")


@admin.register(PaidLeaveGrant)
class PaidLeaveGrantAdmin(admin.ModelAdmin):
    list_display = ("employee", "grant_date", "expiry_date", "granted_days", "remaining_days")
    list_filter = ("grant_date", "expiry_date")
    search_fields = ("employee__full_name", "employee__employee_code")


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "target_date", "leave_type", "status", "reason")
    list_filter = ("status", "leave_type", "target_date")
    search_fields = ("employee__full_name", "employee__employee_code", "reason")


@admin.register(AdvancePayment)
class AdvancePaymentAdmin(admin.ModelAdmin):
    list_display = ("employee", "desired_date", "amount", "status", "work_period_note")
    list_filter = ("status", "desired_date")
    search_fields = ("employee__full_name", "employee__employee_code", "work_period_note")


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = ("employee", "doc_type", "title", "expiry_date", "uploaded_at")
    list_filter = ("doc_type", "expiry_date")
    search_fields = ("employee__full_name", "employee__employee_code", "title")