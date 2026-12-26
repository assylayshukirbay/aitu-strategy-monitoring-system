import csv
from django import forms
from django.utils.translation import get_language
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.db.models import Q
from django.contrib import messages
from .models import Annual, Department, Goal, KPI, Profile


def tr(en, ru):
    return ru if get_language() == "ru" else en


def scope(user):
    qs = Annual.objects.select_related("kpi__department", "kpi__goal", "author")
    if user.is_superuser:
        return "admin", qs
    profile = get_object_or_404(Profile, user=user)
    if profile.role == "unit" and profile.department_id:
        return "unit", qs.filter(kpi__department_id=profile.department_id)
    if profile.role not in ("management", "strategy"):
        raise PermissionDenied
    return profile.role, qs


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


def annotate(row):
    row.label = labels()[row.status]
    return row


def safe(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


@login_required
def index(request, page="home"):
    role, base = scope(request.user)
    params = request.GET
    year = (
        int(params["year"])
        if params.get("year") in map(str, range(2026, 2031))
        else 2026
    )
    qs = base.filter(year=year)
    deps = Department.objects.filter(pk__in=base.values("kpi__department"))
    goals = Goal.objects.filter(pk__in=base.values("kpi__goal"))
    for key in ["department", "goal"]:
        val = params.get(key, "")
        if val.isascii() and val.isdigit() and len(val) < 10:
            qs = qs.filter(**{"kpi__" + key: val})
    q = params.get("q", "").strip()
    if q:
        qs = qs.filter(
            Q(kpi__en__icontains=q)
            | Q(kpi__ru__icontains=q)
            | Q(kpi__code__icontains=q)
        )
    rows = [annotate(x) for x in qs]
    if params.get("status") in labels():
        rows = [r for r in rows if r.status == params["status"]]
    if page == "export":
        res = HttpResponse(content_type="text/csv; charset=utf-8")
        res["Content-Disposition"] = f'attachment; filename="demo-{year}.csv"'
        res.write("\ufeff")
        writer = csv.writer(res)
        writer.writerow(
            tr(
                "Code,KPI,Department,Year,Target,Demo actual,Status,Source",
                "Код,Показатель,Отдел,Год,План,Учебный факт,Статус,Источник",
            ).split(",")
        )
        for a in rows:
            writer.writerow(
                [
                    safe(a.kpi.code),
                    safe(a.kpi),
                    safe(a.kpi.department),
                    year,
                    a.plan,
                    a.fact,
                    a.label,
                    a.kpi.source,
                ]
            )
        return res
    chart = []
    for d in deps:
        group = [r for r in rows if r.kpi.department_id == d.pk]
        if group:
            chart.append(
                [
                    str(d),
                    sum(r.actual is not None for r in group),
                    sum(r.actual is None for r in group),
                ]
            )
    counts = {k: sum(r.status == k for r in rows) for k in labels()}
    met = counts["met"] + counts["done"]
    missing = sum(x.actual is None for x in rows)
    attention = [r for r in rows if r.status not in ("done", "met")]
    return render(
        request,
        "list.html",
        dict(
            role=role,
            rows=rows,
            year=year,
            years=range(2026, 2031),
            chart=chart,
            met=met,
            missing=missing,
            reported=len(rows) - missing,
            attention=attention,
            goals=goals,
            deps=deps,
            page=page,
            states=labels(),
            params=params,
        ),
    )


@login_required
def detail(request, pk):
    role, qs = scope(request.user)
    r = annotate(get_object_or_404(qs, pk=pk))
    return render(
        request,
        "detail.html",
        dict(
            role=role,
            r=r,
            history=[annotate(a) for a in qs.filter(kpi=r.kpi)],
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
    if k.kind == "stage":
        stages = [("", "—"), (2, labels()["done"])]
        if field == "actual":
            stages.extend([(0, labels()["pending"]), (1, labels()["active"])])
        form.fields["value"] = forms.TypedChoiceField(
            choices=stages,
            coerce=int,
            empty_value=None,
            required=False,
            label=form.fields["value"].label,
        )
    if form.is_valid():
        setattr(r, field, form.cleaned_data["value"])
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
            r.author = request.user
            r.save(update_fields=[field, "author", "updated"])
            messages.success(request, tr("Saved", "Сохранено"))
            return redirect(detail, pk=r.pk)
    return render(
        request, "form.html", dict(role=role, title=str(k), form=form, r=r, page="kpis")
    )


@login_required
@transaction.atomic
def new(request, entity, pk=None):
    role, qs = scope(request.user)
    if role != "strategy":
        raise PermissionDenied
    if entity not in ["goal", "kpi"]:
        raise Http404
    instance = get_object_or_404(KPI, pk=pk) if pk else None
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
        if entity == "kpi" and not pk:
            Annual.objects.bulk_create(
                [Annual(kpi=obj, year=y) for y in range(2026, 2031)]
            )
        messages.success(request, tr("Saved", "Сохранено"))
        return redirect("/kpis/")
    title = (
        tr("New goal", "Новая цель")
        if entity == "goal"
        else (
            tr("Rename KPI", "Изменить название")
            if pk
            else tr("New KPI", "Новый показатель")
        )
    )
    return render(
        request, "form.html", dict(role=role, title=title, form=form, page="kpis")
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
        kpi.years.all().delete()
        kpi.delete()
        messages.success(request, tr("Draft deleted", "Черновик удалён"))
        return redirect("/kpis/")
    return render(request, "discard.html", dict(kpi=kpi, role="strategy", page="kpis"))