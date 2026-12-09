from django.contrib import admin
from .models import (
    Employee,
    PaidLeaveGrant,
    LeaveRequest,
    AdvancePayment,
    EmployeeDocument,
)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_code",
        "full_name",
        "client_company",
        "hire_date",
        "weekly_work_days",
        "status",
    )
    list_filter = ("status", "weekly_work_days", "client_company")
    search_fields = ("employee_code", "full_name", "kana_name", "client_company")


@admin.register(PaidLeaveGrant)
class PaidLeaveGrantAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "grant_date",
        "grant_type",
        "granted_days",
        "remaining_days",
        "expires_at",
    )
    list_filter = ("grant_type", "grant_date")
    search_fields = ("employee__full_name", "employee__employee_code", "note")


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "target_date",
        "leave_type",
        "days_count",
        "status",
        "created_at",
    )
    list_filter = ("status", "leave_type")
    search_fields = ("employee__full_name", "employee__employee_code", "reason")


@admin.register(AdvancePayment)
class AdvancePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "desired_date",
        "amount",
        "status",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("employee__full_name", "employee__employee_code", "work_period_note")


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "doc_type",
        "title",
        "expiry_date",
        "uploaded_at",
    )
    list_filter = ("doc_type",)
    search_fields = ("employee__full_name", "employee__employee_code", "title")