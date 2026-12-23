from datetime import date
from decimal import Decimal
import io
import json
from pathlib import Path
import re

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.hashers import make_password
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
import openpyxl

from .advance_dates import next_advance_pay_date  # noqa: F401
from .forms import (
    AdvanceApplicationForm,
    ClientCompanyForm,
    DocumentFileForm,
    EmployeeForm,
    LeaveApplicationForm,
    PinInputForm,
)
from .models import (
    AdminPin,
    AdvanceApplication,
    ClientCompany,
    DocumentFile,
    Employee,
    LeaveApplication,
)

try:
    from .models import ClientDepartment
except ImportError:
    ClientDepartment = None

try:
    from .models import EmployeeAssignmentHistory
except ImportError:
    EmployeeAssignmentHistory = None

DISPATCH_CONTRACT_TEMPLATE_PATH = (
    Path(settings.BASE_DIR) / "docs" / "2_労働者派遣個別契約書_（持参用）.xlsx"
)


def is_owner_admin(user):
    return user.is_authenticated and user.is_superuser


def _employee_queryset():
    qs = Employee.objects.select_related("client_company")
    if ClientDepartment is not None and hasattr(Employee, "client_department"):
        qs = qs.select_related("client_department")
    return qs


def _resolve_dept(emp):
    if ClientDepartment is not None and hasattr(emp, "client_department"):
        return emp.client_department
    return None


def _parse_date_or_none(raw):
    val = (raw or "").strip()
    if not val:
        return None
    normalized = val.replace("/", "-")
    try:
        return date.fromisoformat(normalized)
    except ValueError:
        return None


def _parse_bool(raw, default=False):
    if raw is None:
        return default
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def _format_period(start_date, end_date):
    s = start_date.isoformat() if hasattr(start_date, "isoformat") else str(start_date or "").strip()
    e = end_date.isoformat() if hasattr(end_date, "isoformat") else str(end_date or "").strip()
    if s or e:
        return f"{s} \u301c {e}".strip(" \u301c")
    return ""


def _fmt_reiwa_date(val):
    if not val:
        return ""
    if isinstance(val, str):
        val = _parse_date_or_none(val)
    if not val:
        return ""
    reiwa_year = val.year - 2018
    if reiwa_year <= 0:
        return val.strftime("%Y年%m月%d日")
    return f"令和{reiwa_year}年{val.month}月{val.day}日"


@login_required
def employee_list(request):
    employees = _employee_queryset().all()
    return render(request, "staff_hub/employee_list.html", {"employees": employees})


@login_required
def employee_create(request):
    if request.method == "POST":
        form = EmployeeForm(request.POST, request.FILES)
        if form.is_valid():
            emp = form.save()
            messages.success(request, f"{emp.name} さんを登録しました。")
            return redirect("staff_hub:employee_detail", pk=emp.pk)
        else:
            messages.error(request, f"入力内容を確認してください：{form.errors.as_text()}")
    else:
        form = EmployeeForm(initial={"hire_date": date.today()})
    return render(request, "staff_hub/employee_form.html", {"form": form, "title": "新規入社"})


@login_required
def employee_detail(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)

    if request.method == "POST" and "save_doc" in request.POST:
        kind = request.POST.get("doc_kind")
        existing = DocumentFile.objects.filter(employee=emp, doc_kind=kind).first()
        doc_form = DocumentFileForm(request.POST, request.FILES, instance=existing)
        if doc_form.is_valid():
            doc = doc_form.save(commit=False)
            doc.employee = emp
            doc.save()
            messages.success(request, f"{doc.get_doc_kind_display()} を保存・差し替えしました。")
            return redirect("staff_hub:employee_detail", pk=emp.pk)
    else:
        doc_form = DocumentFileForm()

    if request.method == "POST" and "save_leave" in request.POST:
        leave_form = LeaveApplicationForm(request.POST)
        if leave_form.is_valid():
            app_obj = leave_form.save(commit=False)
            app_obj.employee = emp
            has_overlap = LeaveApplication.objects.filter(
                employee=emp,
                start_date__lte=app_obj.end_date,
                end_date__gte=app_obj.start_date,
            ).exclude(status="rejected").exists()

            if has_overlap:
                messages.error(request, "指定された日程の有給申請はすでに登録されています（同日・重複申請はできません）。")
            elif app_obj.days > emp.remaining_leave_days:
                messages.error(request, "残有給日数を超えています。")
            else:
                app_obj.save()
                messages.success(request, "有給申請を登録しました（承認後に消化日数へ反映されます）。")
                return redirect("staff_hub:employee_detail", pk=emp.pk)
    else:
        leave_form = LeaveApplicationForm(initial={"start_date": date.today(), "end_date": date.today()})

    if request.method == "POST" and "save_advance" in request.POST:
        adv_form = AdvanceApplicationForm(request.POST)
        if adv_form.is_valid():
            adv_obj = adv_form.save(commit=False)
            adv_obj.employee = emp
            adv_obj.save()
            messages.success(request, f"{adv_obj.amount:,}円 の前払い申請を登録しました。")
            return redirect("staff_hub:employee_detail", pk=emp.pk)
    else:
        adv_form = AdvanceApplicationForm()

    session_key = f"pin_ok_emp_{emp.pk}"
    can_access_mynumber = is_owner_admin(request.user)
    is_unlocked = can_access_mynumber and bool(request.session.get(session_key, False))
    pin_form = PinInputForm()

    if request.method == "POST" and "unlock_pin" in request.POST:
        if not can_access_mynumber:
            messages.error(request, "閲覧権限がありません。")
        else:
            pin_form = PinInputForm(request.POST)
            if pin_form.is_valid():
                pin_obj = AdminPin.objects.filter(user=request.user).first()
                if pin_obj and pin_obj.verify_pin(pin_form.cleaned_data["pin"]):
                    request.session[session_key] = True
                    is_unlocked = True
                    messages.success(request, "暗証番号を確認しました。")
                else:
                    messages.error(request, "暗証番号が違います。")
    elif request.method == "POST" and "lock_pin" in request.POST:
        request.session[session_key] = False
        is_unlocked = False

    _booked_ranges = [
        {"start": item.start_date.isoformat(), "end": item.end_date.isoformat()}
        for item in emp.leave_apps.all().only("start_date", "end_date")
    ]
    booked_leave_ranges_json = json.dumps(_booked_ranges)
    _booked_advance_dates = [
        item.pay_date.isoformat()
        for item in emp.advance_apps.all().only("pay_date")
        if getattr(item, "pay_date", None)
    ]
    booked_advance_dates_json = json.dumps(_booked_advance_dates)
    histories = (
        emp.assignment_histories.select_related("client", "department")[:20]
        if EmployeeAssignmentHistory is not None and hasattr(emp, "assignment_histories")
        else []
    )
    return render(
        request,
        "staff_hub/employee_detail.html",
        {
            "emp": emp,
            "dept": _resolve_dept(emp),
            "histories": histories,
            "total_leave_days": emp.statutory_total_days(),
            "remaining_leave_days": emp.remaining_leave_days,
            "doc_form": doc_form,
            "leave_form": leave_form,
            "adv_form": adv_form,
            "pin_form": pin_form,
            "docs": emp.docs.all(),
            "leave_apps": emp.leave_apps.all()[:10],
            "booked_leave_ranges_json": booked_leave_ranges_json,
            "advance_apps": emp.advance_apps.all()[:10],
            "booked_advance_dates_json": booked_advance_dates_json,
            "can_access_mynumber": can_access_mynumber,
            "is_unlocked": is_unlocked,
        },
    )


@login_required
def employee_edit(request, pk):
    emp = get_object_or_404(Employee, pk=pk)
    if request.method == "POST":
        post_data = request.POST.copy()
        if not post_data.get("hire_date") and emp.hire_date:
            post_data["hire_date"] = emp.hire_date.isoformat()
        if not post_data.get("weekly_days"):
            post_data["weekly_days"] = str(emp.weekly_days or 5)
        if not post_data.get("leave_adjust"):
            post_data["leave_adjust"] = str(emp.leave_adjust if emp.leave_adjust is not None else "0.0")
        if not post_data.get("nationality"):
            post_data["nationality"] = emp.nationality or "日本"

        form = EmployeeForm(post_data, request.FILES, instance=emp)
        if form.is_valid():
            form.save()
            messages.success(request, "情報を訂正しました。")
            return HttpResponse("""<!doctype html>
<html><head><meta charset="utf-8"><script>
(function(){
  try {
    if (window.opener && !window.opener.closed) {
      window.opener.location.reload();
      window.close();
      return;
    }
  } catch (e) {}
  try {
    if (window.parent && window.parent !== window) {
      window.parent.location.reload();
      return;
    }
  } catch (e) {}
  window.location.replace("/hub/employees/");
})();
</script></head><body></body></html>""")
        else:
            err_items = []
            for fname, errs in form.errors.items():
                label = form.fields[fname].label if fname in form.fields else fname
                err_items.append(f"{label}: {errs.as_text().replace('*', '').strip()}")
            messages.error(request, "保存できませんでした: " + " / ".join(err_items))
    else:
        form = EmployeeForm(instance=emp)
    return render(request, "staff_hub/employee_form.html", {"form": form, "emp": emp, "title": "情報訂正"})


@login_required
def employee_quit(request, pk):
    emp = get_object_or_404(Employee, pk=pk)
    if request.method == "POST":
        emp.status = "retired"
        emp.quit_date = date.today()
        emp.save(update_fields=["status", "quit_date"])
        messages.success(request, f"{emp.name} さんを退社処理しました。")
    return redirect("staff_hub:employee_detail", pk=emp.pk)


@login_required
def client_list(request):
    edit_id = request.POST.get("edit_id") or request.GET.get("edit")
    editing_client = None
    if edit_id:
        editing_client = get_object_or_404(ClientCompany, pk=edit_id)

    if request.method == "POST":
        form = ClientCompanyForm(request.POST, instance=editing_client)
        if form.is_valid():
            form.save()
            if editing_client:
                messages.success(request, f"派遣先「{editing_client.name}」を更新しました。")
            else:
                messages.success(request, "派遣先会社を登録しました。")
            return redirect("staff_hub:client_list")
    else:
        form = ClientCompanyForm(instance=editing_client)

    clients_qs = ClientCompany.objects.all()
    if ClientDepartment is not None:
        clients_qs = clients_qs.prefetch_related("departments")

    return render(
        request,
        "staff_hub/client_list.html",
        {
            "form": form,
            "clients": clients_qs,
            "editing_client": editing_client,
        },
    )


@login_required
@require_POST
def client_department_create(request, client_pk):
    client = get_object_or_404(ClientCompany, pk=client_pk)
    if ClientDepartment is None:
        messages.error(request, "ClientDepartment モデルが未追加のため、先にモデル追加とマイグレーションを行ってください。")
        return redirect(f"/hub/clients/?edit={client.pk}")

    name = (request.POST.get("name") or "").strip()
    if not name:
        messages.error(request, "部署・ライン名を入力してください。")
        return redirect(f"/hub/clients/?edit={client.pk}")

    dept = ClientDepartment(
        client=client,
        name=name,
        job_description=(request.POST.get("job_description") or "").strip(),
        workplace_name=(request.POST.get("workplace_name") or "").strip(),
        workplace_address=(request.POST.get("workplace_address") or "").strip(),
        client_manager_name=(request.POST.get("client_manager_name") or "").strip(),
        commander_name=(request.POST.get("commander_name") or "").strip(),
        conflict_date=(request.POST.get("conflict_date") or "").strip(),
        personal_conflict_date=(request.POST.get("personal_conflict_date") or "").strip(),
        contract_start_date=_parse_date_or_none(request.POST.get("contract_start_date")),
        contract_end_date=_parse_date_or_none(request.POST.get("contract_end_date")),
        shift_1_time=(request.POST.get("shift_1_time") or "").strip(),
        shift_2_time=(request.POST.get("shift_2_time") or "").strip(),
        shift_3_time=(request.POST.get("shift_3_time") or "").strip(),
        break_morning=(request.POST.get("break_morning") or "").strip(),
        break_noon=(request.POST.get("break_noon") or "").strip(),
        break_evening=(request.POST.get("break_evening") or "").strip(),
    )
    dept.save()
    messages.success(request, f"部署「{dept.name}」を追加しました。")
    return redirect(f"/hub/clients/?edit={client.pk}")


@login_required
@require_POST
def client_department_update(request, client_pk, dept_pk):
    client = get_object_or_404(ClientCompany, pk=client_pk)
    if ClientDepartment is None:
        messages.error(request, "ClientDepartment モデルが未追加のため、先にモデル追加とマイグレーションを行ってください。")
        return redirect(f"/hub/clients/?edit={client.pk}")

    dept = get_object_or_404(ClientDepartment, pk=dept_pk, client=client)
    name = (request.POST.get("name") or "").strip()
    if not name:
        messages.error(request, "部署・ライン名を入力してください。")
        return redirect(f"/hub/clients/?edit={client.pk}")

    dept.name = name
    dept.job_description = (request.POST.get("job_description") or "").strip()
    dept.workplace_name = (request.POST.get("workplace_name") or "").strip()
    dept.workplace_address = (request.POST.get("workplace_address") or "").strip()
    dept.client_manager_name = (request.POST.get("client_manager_name") or "").strip()
    dept.commander_name = (request.POST.get("commander_name") or "").strip()
    if "conflict_date" in request.POST:
        dept.conflict_date = (request.POST.get("conflict_date") or "").strip()
    if "personal_conflict_date" in request.POST:
        dept.personal_conflict_date = (request.POST.get("personal_conflict_date") or "").strip()
    if "contract_start_date" in request.POST:
        dept.contract_start_date = _parse_date_or_none(request.POST.get("contract_start_date"))
    if "contract_end_date" in request.POST:
        dept.contract_end_date = _parse_date_or_none(request.POST.get("contract_end_date"))
    dept.shift_1_time = (request.POST.get("shift_1_time") or "").strip()
    dept.shift_2_time = (request.POST.get("shift_2_time") or "").strip()
    dept.shift_3_time = (request.POST.get("shift_3_time") or "").strip()
    dept.break_morning = (request.POST.get("break_morning") or "").strip()
    dept.break_noon = (request.POST.get("break_noon") or "").strip()
    dept.break_evening = (request.POST.get("break_evening") or "").strip()
    dept.save()

    messages.success(request, f"部署「{dept.name}」を更新しました。")
    return redirect(f"/hub/clients/?edit={client.pk}")


@login_required
def client_departments_json(request, client_pk):
    if ClientDepartment is None:
        return JsonResponse({"departments": []})
    depts = ClientDepartment.objects.filter(client_id=client_pk, is_active=True).values(
        "id",
        "name",
        "job_description",
        "shift_1_time",
        "shift_2_time",
        "shift_3_time",
    )
    return JsonResponse({"departments": list(depts)})


@login_required
@user_passes_test(is_owner_admin)
def pin_setup(request):
    if request.method == "POST":
        form = PinInputForm(request.POST)
        if form.is_valid():
            raw = form.cleaned_data["pin"]
            obj, _ = AdminPin.objects.get_or_create(
                user=request.user,
                defaults={"pin_hash": make_password(raw)},
            )
            obj.set_pin(raw)
            obj.save()
            messages.success(request, "マイナンバー用の暗証番号を設定しました。")
            return redirect("staff_hub:employee_list")
    else:
        form = PinInputForm()
    return render(request, "staff_hub/pin_setup.html", {"form": form})


@login_required
def leave_list(request):
    apps = LeaveApplication.objects.select_related("employee", "employee__client_company").order_by("-created_at")
    return render(
        request,
        "staff_hub/leave_list.html",
        {
            "apps": apps,
            "active_menu": "leave",
            "page_title": "有給申請一覧",
            "page_desc": "従業員の有給休暇申請履歴を確認できます。",
        },
    )


@login_required
def advance_list(request):
    apps = AdvanceApplication.objects.select_related("employee", "employee__client_company").order_by("-created_at")
    return render(
        request,
        "staff_hub/advance_list.html",
        {
            "apps": apps,
            "active_menu": "advance",
            "page_title": "前払い申請一覧",
            "page_desc": "従業員の前払い申請履歴を確認できます。",
        },
    )


@login_required
def shakai_hoken_list(request):
    employees = _employee_queryset().order_by("employee_no")
    return render(
        request,
        "staff_hub/shakai_hoken_list.html",
        {
            "employees": employees,
            "active_menu": "shakai",
            "page_title": "社会保険申請",
            "page_desc": "健康保険・厚生年金の加入状況と資格取得日を確認できます。",
        },
    )


@login_required
def koyo_hoken_list(request):
    employees = _employee_queryset().order_by("employee_no")
    return render(
        request,
        "staff_hub/koyo_hoken_list.html",
        {
            "employees": employees,
            "active_menu": "koyo",
            "page_title": "雇用保険申請",
            "page_desc": "雇用保険の加入状況・資格取得日・被保険者番号を確認できます。",
        },
    )


@login_required
@require_POST
def approve_leave(request, pk):
    app_obj = get_object_or_404(LeaveApplication.objects.select_related("employee"), pk=pk)
    if app_obj.status != "approved":
        emp = app_obj.employee
        days = app_obj.days or Decimal("0.0")
        app_obj.status = "approved"
        app_obj.approved_at = timezone.now()
        app_obj.save(update_fields=["status", "approved_at"])
        if days > 0:
            emp.leave_used = ((emp.leave_used or Decimal("0.0")) + Decimal(str(days))).quantize(Decimal("0.1"))
            emp.save(update_fields=["leave_used"])
    return redirect("staff_hub:leave_list")


@login_required
@require_POST
def approve_advance(request, pk):
    app_obj = get_object_or_404(AdvanceApplication, pk=pk)
    if app_obj.status != "approved":
        app_obj.status = "approved"
        app_obj.approved_at = timezone.now()
        app_obj.save(update_fields=["status", "approved_at"])
        messages.success(request, f"{app_obj.employee.name} さんの前払い申請（{app_obj.amount}円）を承認しました。")
    return redirect("staff_hub:advance_list")


@login_required
@require_POST
def cancel_leave(request, pk):
    app_obj = get_object_or_404(LeaveApplication.objects.select_related("employee"), pk=pk)
    emp = app_obj.employee
    emp_name = emp.name
    days = Decimal(str(app_obj.days or Decimal("0.0")))
    was_approved = (app_obj.status == "approved")
    app_obj.delete()
    if was_approved and days > 0:
        current_used = Decimal(str(emp.leave_used or Decimal("0.0")))
        restored = current_used - days
        if restored < Decimal("0.0"):
            restored = Decimal("0.0")
        emp.leave_used = restored.quantize(Decimal("0.1"))
        emp.save(update_fields=["leave_used"])
    return redirect("staff_hub:leave_list")


@login_required
@require_POST
def cancel_advance(request, pk):
    app_obj = get_object_or_404(AdvanceApplication, pk=pk)
    emp_name = app_obj.employee.name
    amount = app_obj.amount
    app_obj.delete()
    messages.info(request, f"{emp_name} さんの前払い申請（{amount}円）をキャンセルして削除しました。")
    return redirect("staff_hub:advance_list")


@login_required
def employee_contract_pt(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)
    client = emp.client_company
    dept = _resolve_dept(emp)
    base_wage = int(emp.hourly_wage or 1500)
    ot_rate = round(base_wage * 1.25)
    hol_rate = round(base_wage * 1.35)
    night_diff = round(base_wage * 0.25)
    ctx = {
        "emp": emp,
        "client": client,
        "dept": dept,
        "base_wage": base_wage,
        "ot_rate": ot_rate,
        "hol_rate": hol_rate,
        "night_diff": night_diff,
        "lbl_print": "印刷 / PDF",
        "lbl_back": "従業員詳細へ戻る",
        "lbl_blue": "青：派遣先・従業員情報",
        "lbl_yellow": "黄：SIM / NÃO選択",
        "lbl_green": "緑：計算式自動反映",
    }
    return render(request, "staff_hub/employee_contract_pt.html", ctx)


@login_required
def employee_working_conditions(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)
    client = emp.client_company
    dept = _resolve_dept(emp)

    if request.method == "POST":
        contract_type_val = request.POST.get("contract_type", "").strip()
        hire_date_val = request.POST.get("hire_date", "").strip()
        start_date_val = request.POST.get("start_date", "").strip()
        end_date_val = request.POST.get("end_date", "").strip()

        if contract_type_val in ("new", "renewal"):
            request.session[f"contract_type_{emp.pk}"] = contract_type_val
        if hire_date_val:
            parsed_hire = _parse_date_or_none(hire_date_val)
            if parsed_hire and hasattr(emp, "hire_date"):
                try:
                    emp.hire_date = parsed_hire
                    emp.save(update_fields=["hire_date"])
                except Exception:
                    pass
            request.session[f"hire_date_{emp.pk}"] = (
                parsed_hire.isoformat() if parsed_hire else hire_date_val
            )
        parsed_start = _parse_date_or_none(start_date_val)
        parsed_end = _parse_date_or_none(end_date_val)
        request.session[f"start_date_{emp.pk}"] = (
            parsed_start.isoformat() if parsed_start else start_date_val
        )
        request.session[f"end_date_{emp.pk}"] = (
            parsed_end.isoformat() if parsed_end else end_date_val
        )

    contract_type = request.session.get(f"contract_type_{emp.pk}", "new")
    hire_date_str = (
        request.session.get(f"hire_date_{emp.pk}", "")
        or str(getattr(emp, "hire_date", "") or "")
    )
    start_date_str = request.session.get(f"start_date_{emp.pk}", "")
    end_date_str = request.session.get(f"end_date_{emp.pk}", "")

    period_str = _format_period(start_date_str, end_date_str)
    dept_period_str = ""
    if dept is not None:
        dept_period_str = _format_period(
            getattr(dept, "contract_start_date", None),
            getattr(dept, "contract_end_date", None),
        )

    contract_type_label = "新規入社" if contract_type == "new" else "契約の更新"

    commute_km = getattr(emp, "commute_km", None) or getattr(client, "commute_km", None) or 10
    commute_total = int((Decimal(str(commute_km)) * Decimal("10") * Decimal("21")).quantize(Decimal("1")))
    base_wage = int(getattr(emp, "hourly_wage", 0) or 1500)
    ot_rate = round(base_wage * 1.25)
    hol_rate = round(base_wage * 1.35)
    night_rate = round(base_wage * 0.25)

    histories = (
        emp.assignment_histories.select_related("client", "department")[:20]
        if EmployeeAssignmentHistory is not None and hasattr(emp, "assignment_histories")
        else []
    )

    ctx = {
        "emp": emp,
        "client": client,
        "dept": dept,
        "histories": histories,
        "contract_type": contract_type,
        "contract_type_label": contract_type_label,
        "hire_date_str": hire_date_str,
        "start_date_str": start_date_str,
        "end_date_str": end_date_str,
        "period_str": period_str,
        "dept_period_str": dept_period_str,
        "commute_km": commute_km,
        "commute_total": commute_total,
        "base_wage": base_wage,
        "ot_rate": ot_rate,
        "hol_rate": hol_rate,
        "night_rate": night_rate,
    }
    return render(request, "staff_hub/employee_working_conditions.html", ctx)


def _build_contract_context(request, emp):
    client = getattr(emp, "client_company", None)
    dept = _resolve_dept(emp) or getattr(emp, "department", None)

    hire_date_str = request.POST.get("hire_date") or ""
    start_date_str = request.POST.get("start_date") or ""
    end_date_str = request.POST.get("end_date") or ""
    contract_type = request.POST.get("contract_type") or "new"

    if start_date_str and end_date_str:
        period_str = f"{start_date_str} \u301c {end_date_str}"
    elif start_date_str:
        period_str = f"{start_date_str} \u301c"
    else:
        period_str = ""

    base_wage = int(getattr(emp, "hourly_wage", 0) or 0)
    ot_rate = round(base_wage * 1.25) if base_wage else 0
    hol_rate = round(base_wage * 1.35) if base_wage else 0
    night_rate = round(base_wage * 0.25) if base_wage else 0
    commute_km = getattr(emp, "commute_km", 0) or 0

    return {
        "emp": emp,
        "client": client,
        "dept": dept,
        "contract_type": contract_type,
        "hire_date_str": hire_date_str,
        "period_str": period_str,
        "dept_period_str": period_str,
        "base_wage": base_wage,
        "ot_rate": ot_rate,
        "hol_rate": hol_rate,
        "night_rate": night_rate,
        "commute_km": commute_km,
    }


def _build_dispatch_contract_workbook(request, emp, ctx):
    client = ctx.get("client")
    dept = ctx.get("dept")

    wb = openpyxl.load_workbook(DISPATCH_CONTRACT_TEMPLATE_PATH)
    ws = wb["個別契約書"]

    if "締結前確認（社内用）" in wb.sheetnames:
        del wb["締結前確認（社内用）"]

    issue_date = _parse_date_or_none(request.GET.get("issue_date")) or date.today()
    ws["B2"] = _fmt_reiwa_date(issue_date)

    if client:
        client_name = getattr(client, "name", "") or ""
        client_addr = getattr(client, "address", "") or ""
        client_tel = getattr(client, "tel", "") or getattr(client, "phone", "") or ""
        client_rep = (
            getattr(client, "representative_name", "")
            or getattr(client, "ceo_name", "")
            or ""
        )

        ws["B3"] = re.sub(
            r"^派遣先[^（]+（甲）",
            f"派遣先 {client_name}（甲）",
            ws["B3"].value or "",
        )
        ws["B4"] = f"社名：{client_name} 所在地：{client_addr}"
        ws["B5"] = f"名称：{client_name} 所在地：{client_addr}\n電話：{client_tel}"
        ws["B35"] = (
            f"所在地：{client_addr}\n"
            f"名称：{client_name}\n"
            f"代表者：{client_rep}            印"
        )

    if dept:
        dept_name = getattr(dept, "name", "") or ""
        job_desc = getattr(dept, "job_description", "") or ""
        wp_name = getattr(dept, "workplace_name", "") or (getattr(client, "name", "") if client else "")
        wp_addr = getattr(dept, "workplace_address", "") or (getattr(client, "address", "") if client else "")
        commander = getattr(dept, "commander_name", "") or ""
        manager = getattr(dept, "client_manager_name", "") or ""

        ws["B6"] = f"名称・所在地：{wp_name} {wp_addr}".strip()
        ws["B7"] = f"部署・課等：{dept_name} 組織の長の職名："
        ws["B8"] = f"部署：{dept_name} 役職： 氏名：{commander}"
        ws["B9"] = f"部署：{dept_name} 役職： 氏名：{manager} 電話："
        ws["B14"] = (
            f"具体的な作業内容・付随業務：{job_desc}\n"
            "日雇派遣：☑行わない □行う（法定要件・施行令第4条第1項該当号：   ）"
        )

        start_s = _fmt_reiwa_date(getattr(dept, "contract_start_date", None))
        end_s = _fmt_reiwa_date(getattr(dept, "contract_end_date", None))
        if start_s or end_s:
            ws["B17"] = f"{start_s} ～ {end_s}"

        conflict_raw = getattr(dept, "conflict_date", None)
        if conflict_raw:
            conflict_s = _fmt_reiwa_date(conflict_raw) or str(conflict_raw)
            ws["B18"] = f"{conflict_s} ／ □期間制限対象外（理由：   ）"

        shift_lines = []
        for idx, attr in enumerate(("shift_1_time", "shift_2_time", "shift_3_time"), start=1):
            s_val = (getattr(dept, attr, "") or "").strip()
            if s_val:
                shift_lines.append(f"{idx}直：{s_val}")
        breaks = [
            (getattr(dept, "break_morning", "") or "").strip(),
            (getattr(dept, "break_noon", "") or "").strip(),
            (getattr(dept, "break_evening", "") or "").strip(),
        ]
        breaks = [b for b in breaks if b]
        if shift_lines or breaks:
            b_text = " / ".join(breaks)
            ws["B23"] = "\n".join(shift_lines) + (f"\n休憩：{b_text}" if b_text else "")

    base_wage = ctx.get("base_wage") or 0
    if base_wage:
        ot_rate = ctx.get("ot_rate") or 0
        hol_rate = ctx.get("hol_rate") or 0
        night_rate = ctx.get("night_rate") or 0
        ws["B27"] = (
            f"通常：{base_wage:,}円／時 所定外：{ot_rate:,}円／時 法定時間外：{ot_rate:,}円／時\n"
            f"月60時間超：  円／時 法定休日：{hol_rate:,}円／時 深夜加算：{night_rate:,}円／時\n"
            "重複時の計算方法："
        )

    return wb


@login_required
def employee_dispatch_contract(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)
    ctx = _build_contract_context(request, emp)

    if request.GET.get("format") == "xlsx":
        if not DISPATCH_CONTRACT_TEMPLATE_PATH.exists():
            messages.error(
                request,
                f"個別契約書テンプレートが見つかりません: {DISPATCH_CONTRACT_TEMPLATE_PATH}",
            )
            return render(request, "staff_hub/employee_dispatch_contract.html", ctx)

        wb = _build_dispatch_contract_workbook(request, emp, ctx)
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        safe_name = re.sub(r'[\\/:*?"<>|]+', "_", getattr(emp, "name", "") or str(emp.pk))
        filename = f"労働者派遣個別契約書_{safe_name}_{emp.pk}.xlsx"
        res = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        res["Content-Disposition"] = f'attachment; filename="{filename}"'
        return res

    return render(request, "staff_hub/employee_dispatch_contract.html", ctx)


@login_required
def client_contract_batch(request, client_pk):
    client = get_object_or_404(ClientCompany, pk=client_pk)
    today = date.today()
    warning_days = 30

    departments = (
        list(ClientDepartment.objects.filter(client=client).order_by("sort_order", "id"))
        if ClientDepartment is not None
        else []
    )
    dept_map = {d.pk: d for d in departments}

    employees = list(
        _employee_queryset()
        .filter(client_company=client)
        .exclude(status="retired")
        .order_by("employee_no", "id")
    )

    rows = []
    expiring_count = 0
    expired_count = 0
    for emp in employees:
        dept = _resolve_dept(emp) or (departments[0] if departments else None)
        end_dt = getattr(dept, "contract_end_date", None) if dept else None
        status_code = "none"
        status_label = "期限未設定"
        days_left = None
        if end_dt:
            days_left = (end_dt - today).days
            if days_left < 0:
                status_code = "expired"
                status_label = f"期限切れ（{abs(days_left)}日超過）"
                expired_count += 1
            elif days_left <= warning_days:
                status_code = "soon"
                status_label = f"あと{days_left}日"
                expiring_count += 1
            else:
                status_code = "ok"
                status_label = f"あと{days_left}日"
        rows.append(
            {
                "emp": emp,
                "dept": dept,
                "end_date": end_dt,
                "days_left": days_left,
                "status_code": status_code,
                "status_label": status_label,
                "default_checked": status_code in ("expired", "soon"),
            }
        )

    if request.method == "POST":
        selected_ids = [int(x) for x in request.POST.getlist("employee_ids") if x.isdigit()]
        if not selected_ids:
            messages.error(request, "契約書を発行する従業員を1名以上選択してください。")
            return redirect("staff_hub:client_contract_batch", client_pk=client.pk)

        contract_type = (
            request.POST.get("contract_type")
            if request.POST.get("contract_type") in ("new", "renewal")
            else "renewal"
        )
        start_date = _parse_date_or_none(request.POST.get("start_date"))
        end_date = _parse_date_or_none(request.POST.get("end_date"))
        issue_date = _parse_date_or_none(request.POST.get("issue_date")) or today
        save_history = _parse_bool(request.POST.get("save_history"), default=True)
        update_dept_dates = _parse_bool(request.POST.get("update_dept_dates"), default=False)

        period_str = _format_period(start_date, end_date)
        selected_emps = [e for e in employees if e.pk in set(selected_ids)]

        if update_dept_dates and (start_date or end_date) and ClientDepartment is not None:
            target_dept_ids = {
                getattr(_resolve_dept(e), "pk", None)
                for e in selected_emps
                if getattr(_resolve_dept(e), "pk", None)
            }
            for d_id in target_dept_ids:
                d_obj = dept_map.get(d_id)
                if d_obj:
                    update_fields = []
                    if start_date:
                        d_obj.contract_start_date = start_date
                        update_fields.append("contract_start_date")
                    if end_date:
                        d_obj.contract_end_date = end_date
                        update_fields.append("contract_end_date")
                    if update_fields:
                        d_obj.save(update_fields=update_fields)

        saved_count = 0
        skipped_count = 0
        contracts = []

        for emp in selected_emps:
            dept = _resolve_dept(emp) or (departments[0] if departments else None)

            if save_history and EmployeeAssignmentHistory is not None and start_date and end_date:
                exists = EmployeeAssignmentHistory.objects.filter(
                    employee=emp,
                    client=client,
                    department=dept,
                    start_date=start_date,
                    end_date=end_date,
                ).exists()
                if exists:
                    skipped_count += 1
                else:
                    create_kwargs = {
                        "employee": emp,
                        "client": client,
                        "department": dept,
                        "start_date": start_date,
                        "end_date": end_date,
                    }
                    model_fields = {f.name for f in EmployeeAssignmentHistory._meta.fields}
                    if "contract_type" in model_fields:
                        create_kwargs["contract_type"] = contract_type
                    EmployeeAssignmentHistory.objects.create(**create_kwargs)
                    saved_count += 1

            post_backup = request.POST
            mutable_post = request.POST.copy()
            mutable_post["contract_type"] = contract_type
            mutable_post["hire_date"] = issue_date.isoformat()
            if start_date:
                mutable_post["start_date"] = start_date.isoformat()
            if end_date:
                mutable_post["end_date"] = end_date.isoformat()
            request.POST = mutable_post
            try:
                item_ctx = _build_contract_context(request, emp)
            finally:
                request.POST = post_backup

            item_ctx["dept"] = dept
            item_ctx["period_str"] = period_str or item_ctx.get("period_str", "")
            contracts.append(item_ctx)

        return render(
            request,
            "staff_hub/employee_dispatch_contract_batch.html",
            {
                "client": client,
                "contracts": contracts,
                "contract_type": contract_type,
                "issue_date_str": issue_date.isoformat(),
                "period_str": period_str,
                "saved_count": saved_count,
                "skipped_count": skipped_count,
            },
        )

    return render(
        request,
        "staff_hub/client_contract_batch.html",
        {
            "client": client,
            "departments": departments,
            "rows": rows,
            "today": today,
            "warning_days": warning_days,
            "expiring_count": expiring_count,
            "expired_count": expired_count,
            "default_start_date": today.isoformat(),
            "has_history_model": EmployeeAssignmentHistory is not None,
        },
    )


@login_required
def employee_agency_ledger(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)
    ctx = _build_contract_context(request, emp)
    ctx["ledger_title"] = "派遣元管理台帳"
    return render(request, "staff_hub/employee_agency_ledger.html", ctx)


@login_required
def employee_client_ledger(request, pk):
    emp = get_object_or_404(_employee_queryset(), pk=pk)
    ctx = _build_contract_context(request, emp)
    ctx["ledger_title"] = "派遣先管理台帳"
    return render(request, "staff_hub/employee_client_ledger.html", ctx)