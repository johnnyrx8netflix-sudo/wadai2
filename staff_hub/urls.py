from django.urls import path
from . import views

app_name = "staff_hub"

urlpatterns = [
    path("", views.employee_list, name="index"),
    path("employees/", views.employee_list, name="employee_list"),
    path("employees/new/", views.employee_create, name="employee_create"),
    path("employees/<int:pk>/", views.employee_detail, name="employee_detail"),
    path("employees/<int:pk>/edit/", views.employee_edit, name="employee_edit"),
    path("employees/<int:pk>/quit/", views.employee_quit, name="employee_quit"),
    path("clients/", views.client_list, name="client_list"),
    path(
        "clients/<int:client_pk>/contracts/batch/",
        views.client_contract_batch,
        name="client_contract_batch",
    ),
    path(
        "clients/<int:client_pk>/departments/create/",
        views.client_department_create,
        name="client_department_create",
    ),
    path(
        "clients/<int:client_pk>/departments/<int:dept_pk>/update/",
        views.client_department_update,
        name="client_department_update",
    ),
    path(
        "clients/<int:client_pk>/departments.json",
        views.client_departments_json,
        name="client_departments_json",
    ),
    path("pin/", views.pin_setup, name="pin_setup"),
    path("leaves/", views.leave_list, name="leave_list"),
    path("leaves/<int:pk>/approve/", views.approve_leave, name="approve_leave"),
    path("leaves/<int:pk>/cancel/", views.cancel_leave, name="cancel_leave"),
    path("advances/", views.advance_list, name="advance_list"),
    path("advances/<int:pk>/approve/", views.approve_advance, name="approve_advance"),
    path("advances/<int:pk>/cancel/", views.cancel_advance, name="cancel_advance"),
    path("shakai-hoken/", views.shakai_hoken_list, name="shakai_hoken_list"),
    path("koyo-hoken/", views.koyo_hoken_list, name="koyo_hoken_list"),
    path("employees/<int:pk>/contract-pt/", views.employee_contract_pt, name="employee_contract_pt"),
    path("employees/<int:pk>/working-conditions/", views.employee_working_conditions, name="employee_working_conditions"),
    path("employees/<int:pk>/dispatch-contract/", views.employee_dispatch_contract, name="employee_dispatch_contract"),
    path("employees/<int:pk>/agency-ledger/", views.employee_agency_ledger, name="employee_agency_ledger"),
    path("employees/<int:pk>/client-ledger/", views.employee_client_ledger, name="employee_client_ledger"),
]