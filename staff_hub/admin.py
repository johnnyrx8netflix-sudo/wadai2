from django.contrib import admin

from .models import (
    AdminPin,
    AdvanceApplication,
    ClientCompany,
    ClientDepartment,
    DocumentFile,
    Employee,
    EmployeeAssignmentHistory,
    LeaveApplication,
)


@admin.register(ClientCompany)
class ClientCompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "closing_day", "payment_day", "conflict_date", "phone")
    search_fields = ("name", "address", "workplace_name")


@admin.register(ClientDepartment)
class ClientDepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "client",
        "name",
        "contract_start_date",
        "contract_end_date",
        "conflict_date",
        "is_active",
    )
    list_filter = ("is_active", "client")
    search_fields = ("name", "client__name", "job_description")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_no",
        "name",
        "status",
        "client_company",
        "client_department",
        "personal_conflict_date",
        "is_indefinite_employment",
        "is_age_60_plus",
    )
    list_filter = ("status", "client_company", "is_indefinite_employment", "is_age_60_plus")
    search_fields = ("employee_no", "name", "furigana")


@admin.register(EmployeeAssignmentHistory)
class EmployeeAssignmentHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "employee",
        "client",
        "org_unit",
        "contract_start_date",
        "contract_end_date",
        "personal_conflict_date",
        "reset_reason",
    )
    list_filter = ("reset_reason", "client")
    search_fields = ("employee__name", "employee__employee_no", "org_unit")
    readonly_fields = ("created_at",)


admin.site.register(DocumentFile)
admin.site.register(LeaveApplication)
admin.site.register(AdvanceApplication)
admin.site.register(AdminPin)