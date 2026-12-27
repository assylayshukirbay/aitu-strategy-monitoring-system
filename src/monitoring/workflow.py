"""Transitions and history shared by list, review and detail views."""

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST

from .access import scope
from .models import Event
from .notifications import deliver
from .navigation import tr, workflows


def actions():
    return {
        "target": tr("Target changed", "Изменение плана"),
        "actual": tr("Draft saved", "Черновик сохранён"),
        "submit": tr("Submitted", "Отправлено на проверку"),
        "review": tr("Review started", "Начата проверка"),
        "approve": tr("Approved", "Утверждено"),
        "return": tr("Returned", "Возвращено на доработку"),
        "create_kpi": tr("KPI created", "KPI создан"),
        "edit_kpi": tr("KPI updated", "KPI изменён"),
        "discard": tr("Draft deleted", "Черновик удалён"),
        "goal": tr("Goal created", "Цель создана"),
        "edit_goal": tr("Goal updated", "Цель изменена"),
        "account": tr("User created", "Пользователь создан"),
        "access": tr("Account updated", "Учётная запись изменена"),
        "department": tr("Department saved", "Подразделение сохранено"),
        "password": tr("Password changed", "Пароль изменён"),
    }


def event(
    request,
    action,
    *,
    row=None,
    subject="",
    department=None,
    before="",
    after="",
    note="",
):
    if row is not None:
        subject = f"{row.kpi.code} / {row.year}"
        department = row.kpi.department
    entry = Event.objects.create(
        actor=request.user,
        action=action,
        annual=row,
        department=department,
        subject=subject[:240],
        before=before,
        after=after,
        note=note,
    )
    deliver(entry)
    return entry


def events_for(request):
    role, _ = scope(request.user)
    events = Event.objects.select_related("actor", "annual", "department")
    if role == "unit":
        return events.filter(department=request.user.profile.department).exclude(
            annual=None
        )
    if role == "management":
        return events.none()
    if role == "strategy":
        return events.exclude(
            action__in=["account", "access", "department", "password"]
        )
    return events


def problem(request, role, text, code=409):
    return render(
        request, "problem.html", dict(role=role, explanation=text), status=code
    )


def stale(request, r):
    return request.POST.get("version", str(r.version)) != str(r.version)


def persist(r, user):
    r.version += 1
    r.author = user
    r.save()


def changed(request, role):
    return problem(
        request,
        role,
        tr(
            "This record has changed. Reopen it before saving.",
            "Запись изменилась. Откройте её заново перед сохранением.",
        ),
    )


# URL actions, permitted role, permissible starting states and destination.
TRANSITIONS = {
    "submit": ("unit", ("draft", "returned"), "submitted"),
    "review": ("strategy", ("submitted",), "review"),
    "approve": ("strategy", ("review",), "approved"),
    "return": ("strategy", ("review",), "returned"),
}


@login_required
@require_POST
@transaction.atomic
def transition(request, pk, action):
    role, qs = scope(request.user)
    if action not in TRANSITIONS or role != TRANSITIONS[action][0]:
        raise PermissionDenied
    r = get_object_or_404(qs.select_for_update(of=("self",)), pk=pk)
    if stale(request, r):
        return changed(request, role)
    _, allowed, destination = TRANSITIONS[action]
    if r.workflow not in allowed:
        return problem(
            request,
            role,
            tr("This step is no longer available.", "Этот этап уже недоступен."),
        )
    if r.actual is None or r.target is None:
        return problem(
            request,
            role,
            tr(
                "Both a target and a result are required.",
                "Для отправки нужны план и результат.",
            ),
        )
    if role == "strategy" and r.submitter_id == request.user.pk:
        raise PermissionDenied
    note = request.POST.get("note", "").strip()
    if len(note) > 800 or (action == "return" and not note):
        return problem(
            request,
            role,
            tr(
                "A correction needs a reason. Comments may contain up to 800 characters.",
                "Укажите причину возврата. Длина комментария до 800 символов.",
            ),
            400,
        )
    before = r.workflow
    if action == "submit":
        r.submitter = request.user
    if action == "approve":
        r.published = r.actual
    r.workflow = destination
    r.full_clean()
    persist(r, request.user)
    event(request, action, row=r, before=before, after=destination, note=note)
    messages.success(request, actions()[action])
    return redirect(f"/item/{r.pk}/")
