from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path(
        "",
        auth_views.LoginView.as_view(
            redirect_authenticated_user=False,
            template_name="hr/login.html",
            next_page="/hub/employees/",
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(next_page="/"), name="logout"),
    path("portal/", views.employee_portal, name="employee_portal"),
    path("apply/", views.employee_portal, name="employee_portal_apply"),
    path("new/", views.new_employee, name="new_employee"),
    path("dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("recalculate/<int:emp_id>/", views.recalculate_leave, name="recalculate_leave"),
    path(
        "leave/<int:req_id>/<str:new_status>/",
        views.update_leave_status,
        name="update_leave_status",
    ),
    path(
        "advance/<int:adv_id>/<str:new_status>/",
        views.update_advance_status,
        name="update_advance_status",
    ),
]