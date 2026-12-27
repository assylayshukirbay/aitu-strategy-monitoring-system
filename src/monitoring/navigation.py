from django.utils.translation import get_language
from .models import Annual
from .notifications import preview


def tr(en, ru):
    return ru if get_language() == "ru" else en


def roles():
    return dict(
        strategy=tr("Strategy staff", "Отдел стратегии"),
        unit=tr("Department representative", "Представитель отдела"),
        management=tr("Management", "Руководство"),
        admin=tr("Administrator", "Администратор"),
    )


def workflows():
    return dict(
        empty=tr("No entry", "Не заполнено"),
        draft=tr("Draft", "Черновик"),
        submitted=tr("Submitted", "Отправлено"),
        review=tr("Under review", "На проверке"),
        returned=tr("Returned", "На доработке"),
        approved=tr("Approved", "Утверждено"),
    )


def sidebar(request):
    u = request.user
    if not u.is_authenticated:
        return {}
    role = (
        "admin" if u.is_superuser else getattr(getattr(u, "profile", None), "role", "")
    )
    count = 0
    if role == "strategy":
        count = Annual.objects.filter(workflow__in=["submitted", "review"]).count()
    if role == "unit":
        count = Annual.objects.filter(
            workflow="returned", kpi__department=u.profile.department
        ).count()
    display = roles().get(role, "")
    if role == "unit" and u.profile.department_id:
        display = str(u.profile.department)
    name = u.get_full_name() or display
    initials = (
        "".join(word[0] for word in name.split()[:2]).upper() or u.username[:2].upper()
    )
    return dict(
        **preview(u, role),
        menu=menu(role),
        role_name=roles().get(role),
        queue_count=count,
        menu_role=role,
        display_name=name,
        initials=initials,
        affiliation=display if u.get_full_name() else "Astana IT University",
    )


def menu(role):
    links = [
        (
            "landing",
            "/",
            {
                "admin": tr("Administration", "Администрирование"),
                "strategy": tr("Workspace", "Рабочий стол"),
                "unit": tr("My workspace", "Мой кабинет"),
                "management": tr("Summary", "Итоги"),
            }.get(role, tr("Home", "Главная")),
        ),
        ("home", "/overview/", tr("Overview", "Обзор")),
        ("goals", "/goals/", tr("Strategic goals", "Цели стратегии")),
        ("kpis", "/kpis/", tr("KPI register", "Реестр KPI")),
    ]
    if role in ("unit", "strategy"):
        links.append(
            (
                "queue",
                "/queue/",
                (
                    tr("Review queue", "Согласование")
                    if role == "strategy"
                    else tr("My submissions", "Мои заявки")
                ),
            )
        )
    if role == "admin":
        links.extend(
            [
                ("people", "/people/", tr("Users", "Пользователи")),
                ("departments", "/departments/", tr("Departments", "Подразделения")),
                ("roles", "/roles/", tr("Roles & access", "Роли и доступ")),
            ]
        )
    links.append(("reports", "/reports/", tr("Reports", "Отчёты")))
    if role != "management":
        links.append(
            ("history", "/history/", tr("Change history", "История изменений"))
        )
    return links
