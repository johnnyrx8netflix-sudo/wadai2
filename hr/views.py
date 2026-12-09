from datetime import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from .models import Employee, LeaveRequest, AdvancePayment, PaidLeaveGrant
from .forms import (
    EmployeeForm,
    LeaveRequestForm,
    AdvancePaymentForm,
    EmployeeDocumentForm,
)
from .services import sync_statutory_paid_leave, consume_paid_leave


def _build_employee_leave_stats(emp):
    if not emp:
        return {"total_granted": 0, "total_used": 0, "remaining": 0}
    grants = list(PaidLeaveGrant.objects.filter(employee=emp))
    total_granted = round(sum(float(g.granted_days or 0) for g in grants), 2)
    total_remaining = round(sum(float(g.remaining_days) for g in grants), 2)
    total_used = round(max(0.0, total_granted - total_remaining), 2)
    remaining_val = getattr(emp, "remaining_paid_leave", total_remaining)
    return {
        "total_granted": total_granted,
        "total_used": total_used,
        "remaining": remaining_val,
    }


def _parse_date_or_none(value):
    if not value:
        return None
    if hasattr(value, "year"):
        return value
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


@login_required(login_url="login")
def admin_dashboard(request):
    query = request.GET.get("q", "").strip()
    employees = Employee.objects.all()
    if query:
        employees = employees.filter(
            Q(full_name__icontains=query)
            | Q(kana_name__icontains=query)
            | Q(employee_code__icontains=query)
            | Q(client_company__icontains=query)
        )

    selected_id = request.GET.get("emp_id")
    selected_emp = None
    if selected_id:
        selected_emp = Employee.objects.filter(pk=selected_id).first()
    if not selected_emp:
        selected_emp = employees.first()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create_employee":
            emp_form = EmployeeForm(request.POST)
            if emp_form.is_valid():
                emp = emp_form.save()
                sync_statutory_paid_leave(emp)
                messages.success(
                    request,
                    f"{emp.full_name} を登録し、法定有給を自動計算しました。",
                )
                return redirect(f"/portal/?emp_id={emp.pk}")
            else:
                messages.error(request, "社員登録の入力内容を確認してください。")
        elif action == "upload_doc" and selected_emp:
            doc_form = EmployeeDocumentForm(request.POST, request.FILES)
            if doc_form.is_valid():
                doc = doc_form.save(commit=False)
                doc.employee = selected_emp
                doc.save()
                messages.success(request, "書類をアップロードしました。")
                return redirect(f"/portal/?emp_id={selected_emp.pk}")

    leave_stats = _build_employee_leave_stats(selected_emp)
    context = {
        "employees": employees,
        "selected_emp": selected_emp,
        "query": query,
        "emp_form": EmployeeForm(),
        "doc_form": EmployeeDocumentForm(),
        "pending_leaves_count": LeaveRequest.objects.filter(status="pending").count(),
        "pending_advances_count": AdvancePayment.objects.filter(status="pending").count(),
        "leave_stats": leave_stats,
    }
    return render(request, "hr/admin_dashboard.html", context)


@login_required(login_url="login")
def new_employee(request):
    if request.method == "POST":
        form = EmployeeForm(request.POST)
        if form.is_valid():
            emp = form.save()
            sync_statutory_paid_leave(emp)
            rem = getattr(
                emp,
                "remaining_paid_leave",
                _build_employee_leave_stats(emp)["remaining"],
            )
            messages.success(
                request,
                f"{emp.full_name} さんを登録しました（有給残：{rem}日）。",
            )
            return redirect(f"/portal/?emp_id={emp.pk}")
        else:
            messages.error(request, "入力内容を確認してください。")
    else:
        form = EmployeeForm(initial={"hire_date": timezone.localdate()})

    return render(request, "hr/new_employee.html", {"form": form})


@login_required(login_url="login")
def recalculate_leave(request, emp_id):
    emp = get_object_or_404(Employee, pk=emp_id)
    sync_statutory_paid_leave(emp)
    messages.success(request, f"{emp.full_name} の法定有給を再計算しました。")
    return redirect(f"/portal/?emp_id={emp.pk}")


@login_required(login_url="login")
def update_leave_status(request, req_id, new_status):
    leave_req = get_object_or_404(LeaveRequest, pk=req_id)
    if leave_req.status == "pending" and new_status in ("approved", "rejected"):
        leave_req.status = new_status
        leave_req.reviewed_at = timezone.now()
        leave_req.reviewed_by = request.user.username
        leave_req.save()
        if new_status == "approved":
            days_val = leave_req.days_count or 1
            consume_paid_leave(leave_req.employee, days_val)
            messages.success(
                request,
                f"有給申請を承認し、{days_val}日を消化しました。",
            )
        else:
            messages.info(request, "有給申請を却下しました。")
    return redirect(f"/portal/?emp_id={leave_req.employee.pk}")


@login_required(login_url="login")
def update_advance_status(request, adv_id, new_status):
    adv = get_object_or_404(AdvancePayment, pk=adv_id)
    if new_status in ("approved", "rejected", "paid"):
        adv.status = new_status
        adv.processed_at = timezone.now()
        adv.save()
        messages.success(
            request,
            f"前払い申請のステータスを「{adv.get_status_display()}」に更新しました。",
        )
    return redirect(f"/portal/?emp_id={adv.employee.pk}")


@login_required(login_url="login")
def employee_portal(request):
    employees = Employee.objects.filter(status="active").order_by("employee_code")
    emp_id = request.GET.get("emp_id") or request.POST.get("emp_id")
    menu = request.GET.get("menu") or request.POST.get("menu") or ""

    selected_emp = None
    if emp_id:
        # 休職・退職に変更した直後も選択表示が切れないよう pk で取得
        selected_emp = Employee.objects.filter(pk=emp_id).first()

    today = timezone.localdate()

    leave_form = LeaveRequestForm(
        initial={
            "target_date": today,
            "leave_type": "full",
        }
    )
    advance_form = AdvancePaymentForm(
        initial={
            "desired_date": today,
        }
    )

    if request.method == "POST":
        if not selected_emp:
            messages.error(request, "対象者を選択してください。")
            return redirect("employee_portal")

        if menu == "leave":
            leave_form = LeaveRequestForm(request.POST)
            if leave_form.is_valid():
                req = leave_form.save(commit=False)
                req.employee = selected_emp
                req.days_count = 1
                rem_days = getattr(
                    selected_emp,
                    "remaining_paid_leave",
                    _build_employee_leave_stats(selected_emp)["remaining"],
                )
                if rem_days < req.days_count:
                    messages.error(
                        request,
                        f"有給残日数（{rem_days}日）が不足しています。",
                    )
                else:
                    req.save()
                    messages.success(request, "有給休暇の申請を受け付けました。")
                    return redirect(f"/portal/?emp_id={selected_emp.pk}")
            else:
                messages.error(request, "有給申請の入力内容を確認してください。")

        elif menu == "advance":
            advance_form = AdvancePaymentForm(request.POST)
            if advance_form.is_valid():
                adv = advance_form.save(commit=False)
                adv.employee = selected_emp
                adv.save()
                messages.success(request, "給与前払いの申請を受け付けました。")
                return redirect(f"/portal/?emp_id={selected_emp.pk}")
            else:
                messages.error(request, "前払い申請の入力内容を確認してください。")

        elif menu == "edit":
            full_name = (request.POST.get("full_name") or "").strip()
            if not full_name:
                messages.error(request, "氏名は必須です。")
            else:
                selected_emp.full_name = full_name
                selected_emp.kana_name = (request.POST.get("kana_name") or "").strip()
                selected_emp.client_company = (request.POST.get("client_company") or "").strip()

                hire_date_parsed = _parse_date_or_none(request.POST.get("hire_date"))
                if hire_date_parsed:
                    selected_emp.hire_date = hire_date_parsed

                hourly_wage_raw = (request.POST.get("hourly_wage") or "").strip()
                if hourly_wage_raw != "":
                    try:
                        selected_emp.hourly_wage = int(float(hourly_wage_raw))
                    except ValueError:
                        pass

                weekly_days_raw = (request.POST.get("weekly_work_days") or "").strip()
                if weekly_days_raw != "":
                    try:
                        selected_emp.weekly_work_days = int(float(weekly_days_raw))
                    except ValueError:
                        pass

                status_val = (request.POST.get("status") or "").strip()
                if status_val in ("active", "inactive"):
                    selected_emp.status = status_val

                selected_emp.phone = (request.POST.get("phone") or "").strip()

                birth_date_raw = (request.POST.get("birth_date") or "").strip()
                if birth_date_raw == "":
                    selected_emp.birth_date = None
                else:
                    birth_date_parsed = _parse_date_or_none(birth_date_raw)
                    if birth_date_parsed:
                        selected_emp.birth_date = birth_date_parsed

                selected_emp.nationality = (request.POST.get("nationality") or "").strip()
                selected_emp.memo = (request.POST.get("memo") or "").strip()
                selected_emp.save()

                try:
                    sync_statutory_paid_leave(selected_emp)
                except Exception:
                    pass

                messages.success(request, f"{selected_emp.full_name} の社員情報を更新しました。")
                return redirect(f"/portal/?emp_id={selected_emp.pk}")

    leave_grants = []
    leave_requests = []
    advance_requests = []
    documents = []

    if selected_emp:
        leave_grants = PaidLeaveGrant.objects.filter(employee=selected_emp).order_by("-grant_date")
        leave_requests = LeaveRequest.objects.filter(employee=selected_emp).order_by("-created_at")
        advance_requests = AdvancePayment.objects.filter(employee=selected_emp).order_by("-created_at")
        documents = selected_emp.documents.all().order_by("-uploaded_at")

    leave_stats = _build_employee_leave_stats(selected_emp)

    return render(
        request,
        "hr/employee_portal.html",
        {
            "employees": employees,
            "selected_emp": selected_emp,
            "menu": menu,
            "leave_form": leave_form,
            "advance_form": advance_form,
            "leave_grants": leave_grants,
            "leave_requests": leave_requests,
            "advance_requests": advance_requests,
            "documents": documents,
            "leave_stats": leave_stats,
        },
    )