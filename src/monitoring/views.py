from django.core.paginator import Paginator
from django import forms
from django.utils.translation import get_language
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.db.models import Q
from django.contrib import messages
from .models import Annual, Department, Goal, KPI


from .access import scope
from .navigation import tr, workflows
from .workflow import event, events_for, problem, changed, stale, persist, actions
from .exports import download
from .dashboard import workspace


def labels():
    return dict(
        met=tr("Achieved", "Достигнуто"),
        miss=tr("Off target", "Не достигнуто"),
        missing=tr("Not reported", "Нет данных"),
        no_target=tr("No target", "Нет плана"),
        pending=tr("Not started", "Не начато"),
        active=tr("In progress", "В работе"),
        done=tr("Completed", "Завершено"),
    )


def annotate(row, published=False):
    if published:
        row.actual = row.published
    row.label = labels()[row.status]
    return row


@login_required
def index(request, page="home"):
    role, base = scope(request.user)
    params = request.GET.copy()
    if page == "landing" and role != "management":
        params.clear()
        params["year"] = request.GET.get("year", "")
    year = (
        int(params["year"])
        if params.get("year") in map(str, range(2026, 2031))
        else 2026
    )
    qs = base.filter(year=year)
    if page == "queue" and not params.get("year"):
        qs = base
    deps = Department.objects.filter(pk__in=base.values("kpi__department"))
    goals = Goal.objects.filter(pk__in=base.values("kpi__goal"))
    for key in ["department", "goal"]:
        val = params.get(key, "")
        if val.isascii() and val.isdigit() and len(val) < 10:
            qs = qs.filter(**{"kpi__" + key: val})
    q = params.get("q", "").strip()
    if q:
        # SQLite's default LIKE does not fold Cyrillic letters.
        matches = [
            k.pk
            for k in KPI.objects.filter(pk__in=qs.values("kpi_id"))
            if any(q.casefold() in text.casefold() for text in (k.en, k.ru, k.code))
        ]
        qs = qs.filter(kpi_id__in=matches)
    if page == "queue":
        if role == "unit":
            qs = qs.filter(workflow__in=["draft", "returned", "submitted", "review"])
        elif role == "strategy":
            qs = qs.filter(workflow__in=["submitted", "review"])
        else:
            raise PermissionDenied
    published = page in ("home", "reports", "export") or role == "management"
    rows = [annotate(x, published) for x in qs]
    if params.get("status") in labels():
        rows = [r for r in rows if r.status == params["status"]]
    if not published and params.get("state") in workflows():
        rows = [r for r in rows if r.workflow == params["state"]]
    if page in ("reports", "export"):
        if params.get("subset") == "attention":
            rows = [r for r in rows if r.status not in ("met", "done")]
        elif params.get("subset") == "deviations":
            rows = [
                r
                for r in rows
                if r.status not in ("met", "done")
                and r.actual is not None
                and r.target is not None
            ]
    if page == "export":
        return download(rows, year, params.get("format") == "xlsx")
    compare = params.get("compare")
    if page == "reports" and compare in map(str, range(2026, 2031)):
        past = dict(base.filter(year=compare).values_list("kpi_id", "published"))
        for x in rows:
            x.previous = x.fmt(past.get(x.kpi_id))
    else:
        compare = ""
    chart = []
    for d in deps.order_by("pk"):
        group = [r for r in rows if r.kpi.department_id == d.pk]
        if group:
            n = sum(r.actual is not None for r in group)
            chart.append(
                dict(
                    dep=d,
                    n=n,
                    missing=len(group) - n,
                    total=len(group),
                    approved=sum(a.workflow == "approved" for a in group),
                    met=sum(a.status in ("met", "done") for a in group),
                )
            )
    if page == "goals":
        if role != "unit":
            goals = Goal.objects.all()
        groups = [
            (goal, [r for r in rows if r.kpi.goal_id == goal.pk])
            for goal in goals.order_by("pk")
        ]
    else:
        groups = []
    counts = {k: sum(r.status == k for r in rows) for k in labels()}
    met = counts["met"] + counts["done"]
    missing = sum(x.actual is None for x in rows)
    attention = [r for r in rows if r.status not in ("done", "met")]
    extra = {}
    template = "list.html"
    if page == "landing":
        template = f"home/{role}.html"
        extra = workspace(request, role, rows, met, len(rows) - missing, year)
    return render(
        request,
        template,
        dict(
            role=role,
            rows=rows,
            year=year,
            years=range(2026, 2031),
            chart=chart,
            largest=max([item["total"] for item in chart], default=1),
            groups=groups,
            published=published,
            workflows=workflows(),
            compare=compare,
            met=met,
            missing=missing,
            reported=len(rows) - missing,
            attention=attention,
            goals=goals,
            deps=deps,
            page=page,
            states=labels(),
            params=params,
            **extra,
        ),
    )


@login_required
def detail(request, pk):
    role, qs = scope(request.user)
    published = role == "management"
    r = annotate(get_object_or_404(qs, pk=pk), published)
    trail = events_for(request).filter(annual=r)
    return render(
        request,
        "detail.html",
        dict(
            role=role,
            r=r,
            deletable=not r.kpi.source
            and not r.kpi.years.filter(
                Q(author__isnull=False)
                | Q(target__isnull=False)
                | Q(actual__isnull=False)
            ).exists(),
            trail=trail,
            correction=trail.filter(action="return").first(),
            published=published,
            history=[annotate(a, published) for a in qs.filter(kpi=r.kpi)],
            page="kpis",
        ),
    )


@login_required
@transaction.atomic
def change(request, pk, field):
    role, qs = scope(request.user)
    if (role, field) not in [("strategy", "target"), ("unit", "actual")]:
        raise PermissionDenied
    r = get_object_or_404(qs.select_for_update(of=("self",)), pk=pk)
    if r.locked:
        return problem(
            request,
            role,
            tr(
                "This entry is locked for review.",
                "Во время проверки запись заблокирована.",
            ),
        )
    if request.method == "POST" and stale(request, r):
        return changed(request, role)
    k = r.kpi

    class Value(forms.Form):
        value = forms.DecimalField(
            required=False,
            max_digits=12,
            decimal_places=2,
            min_value=0,
            label=(
                tr("Annual target", "Годовой план")
                if field == "target"
                else tr("Actual result", "Фактическое значение")
            ),
        )

    form = Value(
        request.POST if request.method == "POST" else None,
        initial={"value": getattr(r, field)},
    )
    if field == "actual":
        form.fields["value"].required = True
    if k.kind == "stage":
        stages = [("", "—"), (2, labels()["done"])]
        if field == "actual":
            stages.extend([(0, labels()["pending"]), (1, labels()["active"])])
        form.fields["value"] = forms.TypedChoiceField(
            choices=stages,
            coerce=int,
            empty_value=None,
            required=field == "actual",
            label=form.fields["value"].label,
        )
    if k.kind == "percent":
        form.fields["value"].help_text = tr(
            "Enter percentage points, e.g. 2.5 for 2.5%.",
            "Введите число в процентах, например 2.5 для 2,5%.",
        )
    if k.kind == "count":
        form.fields["value"].widget.attrs["step"] = "1"
    if form.is_valid():
        old = getattr(r, field)
        value = form.cleaned_data["value"]
        setattr(r, field, value)
        try:
            r.full_clean()
        except ValidationError:
            form.add_error(
                "value",
                tr(
                    "Check the unit and permitted range.",
                    "Проверьте единицы и допустимый диапазон.",
                ),
            )
        else:
            if field == "actual" or value != old:
                if field == "target":
                    r.published = None
                r.workflow = "draft" if r.actual is not None else "empty"
                r.submitter = None
            persist(r, request.user)
            event(request, field, row=r, before=r.fmt(old), after=r.fmt(value))
            messages.success(request, tr("Saved", "Сохранено"))
            return redirect(detail, pk=r.pk)
    return render(
        request,
        "form.html",
        dict(role=role, title=str(k), field=field, form=form, r=r, page="kpis"),
    )


@login_required
@transaction.atomic
def new(request, entity, pk=None):
    role, qs = scope(request.user)
    if role != "strategy":
        raise PermissionDenied
    if entity not in ["goal", "kpi"]:
        raise Http404
    instance = (
        get_object_or_404(KPI if entity == "kpi" else Goal, pk=pk) if pk else None
    )
    previous = instance.en + " / " + instance.ru if instance else ""
    fields = ["en", "ru"]
    if entity == "kpi" and not pk:
        fields += ["code", "department", "goal", "kind", "direction", "ceiling"]
    titles = tr(
        [
            "English name",
            "Russian name",
            "Unique code",
            "Department",
            "Strategic goal",
            "Type",
            "Rule",
            "Maximum percentage (optional)",
        ],
        [
            "Название по-английски",
            "Название по-русски",
            "Уникальный код",
            "Отдел",
            "Стратегическая цель",
            "Тип",
            "Правило",
            "Верхняя граница процента (необязательно)",
        ],
    )
    Form = forms.modelform_factory(
        KPI if entity == "kpi" else Goal,
        fields=fields,
        labels=dict(zip(fields, titles)),
    )
    form = Form(request.POST if request.method == "POST" else None, instance=instance)
    if "kind" in form.fields and get_language() == "ru":
        form.fields["kind"].choices = [
            ("count", "Количество"),
            ("percent", "Процент"),
            ("stage", "Этап"),
        ]
        form.fields["direction"].choices = [("up", "Минимум"), ("down", "Максимум")]
    if form.is_valid():
        obj = form.save()
        action = "edit_" + entity if pk else "create_kpi" if entity == "kpi" else "goal"
        event(
            request,
            action,
            subject=getattr(obj, "code", str(obj)),
            before=previous,
            after=obj.en + " / " + obj.ru,
        )
        if entity == "kpi" and not pk:
            Annual.objects.bulk_create(
                [Annual(kpi=obj, year=y) for y in range(2026, 2031)]
            )
        messages.success(request, tr("Saved", "Сохранено"))
        return redirect("/kpis/" if entity == "kpi" else "/goals/")
    title = (
        (tr("Edit goal", "Изменить цель") if pk else tr("New goal", "Новая цель"))
        if entity == "goal"
        else (
            tr("Rename KPI", "Изменить название")
            if pk
            else tr("New KPI", "Новый показатель")
        )
    )
    return render(
        request,
        "form.html",
        dict(
            role=role,
            title=title,
            form=form,
            page="goals" if entity == "goal" else "kpis",
        ),
    )


@login_required
@transaction.atomic
def discard(request, pk):
    """Remove only a new, untouched draft after explicit confirmation."""
    if scope(request.user)[0] != "strategy":
        raise PermissionDenied
    kpi = get_object_or_404(KPI.objects.select_for_update(), pk=pk)
    years = list(kpi.years.select_for_update())
    if kpi.source or any(
        a.author_id or a.target is not None or a.actual is not None for a in years
    ):
        return HttpResponse(
            tr(
                "Only empty drafts can be deleted.",
                "Можно удалить только пустой черновик.",
            ),
            status=409,
        )
    if request.method == "POST" and request.POST.get("confirm") == "yes":
        event(request, "discard", subject=kpi.code, before=str(kpi))
        kpi.years.all().delete()
        kpi.delete()
        messages.success(request, tr("Draft deleted", "Черновик удалён"))
        return redirect("/kpis/")
    return render(request, "discard.html", dict(kpi=kpi, role="strategy", page="kpis"))


@login_required
def history(request):
    role, _ = scope(request.user)
    if role == "management":
        raise PermissionDenied
    data = events_for(request)
    q = request.GET.get("q", "").strip()
    key = request.GET.get("action", "")
    options = {
        k: v
        for k, v in actions().items()
        if k in data.order_by().values_list("action", flat=True).distinct()
    }
    if q:
        data = data.filter(
            Q(subject__icontains=q)
            | Q(actor__username__icontains=q)
            | Q(note__icontains=q)
        )
    if key in options:
        data = data.filter(action=key)
    page = Paginator(data, 25).get_page(request.GET.get("p"))
    return render(
        request,
        "history.html",
        dict(role=role, page="history", trail=page, options=options, q=q, key=key),
    )
