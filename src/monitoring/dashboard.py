"""Prepare the role-specific views. All annual rows come from the user's scope."""

from collections import Counter
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.utils.translation import get_language

from .navigation import roles, tr
from .models import Department
from .workflow import events_for


def percentage(part, total):
    if not total:
        return "—"
    number = f"{100 * part / total:.1f}".removesuffix(".0")
    if get_language() == "ru":
        number = number.replace(".", ",")
    return number + " %"


def admin_home(request):
    accounts = User.objects.select_related("profile__department").order_by("username")
    q = request.GET.get("q", "").strip()
    group = request.GET.get("role", "")
    visible = accounts
    if q:
        visible = visible.filter(username__icontains=q)
    if group == "admin":
        visible = visible.filter(is_superuser=True)
    elif group in roles():
        visible = visible.filter(profile__role=group, is_superuser=False)
    log = events_for(request).filter(
        action__in=["account", "access", "department", "password"]
    )
    return dict(
        people=Paginator(visible, 8).get_page(request.GET.get("p")),
        user_count=accounts.count(),
        active_count=accounts.filter(is_active=True).count(),
        department_count=Department.objects.count(),
        role_options=roles(),
        q=q,
        group=group,
        latest=log[:3],
    )


def workspace(request, role, rows, met, reported, year):
    if role == "admin":
        return admin_home(request)
    if role == "management":
        total = len(rows)
        return dict(
            coverage=percentage(reported, total),
            unmet=reported - met,
            attainment=percentage(met, total),
            deviations=[
                row
                for row in rows
                if row.actual is not None
                and row.target is not None
                and row.status not in ("met", "done")
            ],
        )
    states = Counter(r.workflow for r in rows)
    awaiting = states["submitted"] + states["review"]
    context = dict(
        approved=states["approved"],
        awaiting=awaiting,
        returned=states["returned"],
        drafts=states["draft"],
        empty=states["empty"],
        completed=percentage(states["approved"], len(rows)),
    )
    trail = events_for(request).filter(annual__year=year)
    if role == "unit":
        priority = ["returned", "draft", "empty"]
        tasks = sorted(
            (r for r in rows if r.workflow in priority),
            key=lambda r: priority.index(r.workflow),
        )
        notes = {}
        for e in trail.filter(action="return"):
            notes.setdefault(e.annual_id, e.note)
        for row in tasks:
            row.reason = notes.get(row.pk, "")
        recent = sorted(
            (r for r in rows if r.submitter_id), key=lambda r: r.updated, reverse=True
        )
        context.update(
            tasks=tasks, recent=recent[:4], unit=request.user.profile.department
        )
    else:
        tabs = {
            "inbox": ["submitted", "review"],
            "returned": ["returned"],
            "approved": ["approved"],
        }
        tab = request.GET.get("tab", "inbox")
        if tab not in tabs:
            tab = "inbox"
        selected = sorted(
            (r for r in rows if r.workflow in tabs[tab]),
            key=lambda r: r.updated,
            reverse=True,
        )
        context.update(
            tab=tab,
            selected=selected[:5],
            latest=trail[:3],
            queue_link=(
                f"/queue/?year={year}"
                if tab == "inbox"
                else f"/kpis/?year={year}&state={tab}"
            ),
        )
    return context
