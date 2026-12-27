"""Role-specific notifications linked to existing audit events."""

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .access import scope
from .models import Notification

AUDIENCES = {
    "submit": ("strategy",),
    "review": ("unit",),
    "return": ("unit",),
    "approve": ("unit", "management"),
    "target": ("unit",),
    "account": ("admin",),
    "access": ("admin",),
    "department": ("admin",),
}


def deliver(event):
    # Called inside the same transaction as the underlying change.
    if (
        event.action in {"access", "department", "target"}
        and event.before == event.after
    ):
        return
    active = User.objects.filter(is_active=True)
    receipts = []
    for role in AUDIENCES.get(event.action, ()):
        if role == "admin":
            users = active.filter(is_superuser=True)
        else:
            users = active.filter(is_superuser=False, profile__role=role)
            if role == "unit":
                if not event.department_id:
                    continue
                users = users.filter(profile__department_id=event.department_id)
        receipts.extend(
            Notification(recipient_id=pk, role=role, event=event)
            for pk in users.values_list("pk", flat=True)
        )
    if receipts:
        Notification.objects.bulk_create(receipts)


def inbox(user, role):
    # Re-check permissions at read time after a transfer or a change of role.
    rows = Notification.objects.filter(recipient=user, role=role)
    if role == "unit":
        dep = user.profile.department_id
        if not dep:
            return rows.none()
        rows = rows.filter(
            event__department_id=dep, event__annual__kpi__department_id=dep
        )
    return rows.select_related("event", "event__annual")


def preview(user, role):
    rows = inbox(user, role)
    return {"unread": rows.filter(read_at=None).count(), "recent_notices": rows[:6]}


@login_required
@never_cache
@require_GET
def panel(request):
    role, _ = scope(request.user)
    return render(request, "notice_panel.html", preview(request.user, role))


@login_required
@never_cache
@require_GET
def history(request):
    role, _ = scope(request.user)
    pages = Paginator(inbox(request.user, role), 20)
    return render(
        request,
        "notifications.html",
        {
            "role": role,
            "page": "notifications",
            "notices": pages.get_page(request.GET.get("p")),
        },
    )


@login_required
@require_POST
def mark_all(request):
    role, _ = scope(request.user)
    inbox(request.user, role).filter(read_at=None).update(read_at=timezone.now())
    return redirect("/notifications/")


@login_required
@require_POST
def open_notice(request, pk):
    role, _ = scope(request.user)
    row = get_object_or_404(inbox(request.user, role), pk=pk)
    if row.read_at is None:
        row.read_at = timezone.now()
        row.save(update_fields=["read_at"])
    event = row.event
    if role == "admin":
        return redirect("/departments/" if event.action == "department" else "/people/")
    if event.annual_id:
        if role == "management":
            return redirect(f"/reports/?year={event.annual.year}")
        return redirect(f"/item/{event.annual_id}/")
    return redirect("/notifications/")
