from django.core.management.base import BaseCommand
from django.db import transaction
from django.contrib.auth.models import User
from monitoring.models import Department, Goal, KPI, Annual, Profile
import secrets

GROUPS = [
    (
        "Academic affairs",
        "Учебный отдел",
        "Personalised and AI-oriented education",
        "Персонификация и AI-ориентация образования",
    ),
    (
        "Research office",
        "Научный отдел",
        "Innovative research and commercialisation",
        "Инновационные исследования и коммерциализация",
    ),
    (
        "Campus services",
        "Служба кампуса",
        "Campus infrastructure",
        "Инфраструктура кампуса",
    ),
]
# Page and local ID together identify the source row. Final argument is fictional.
DATA = [
    (
        0,
        53,
        "1.1.1",
        "New future-oriented programmes",
        "Новые образовательные программы",
        "count",
        [7, 3, None, None, None],
        8,
    ),
    (
        0,
        53,
        "1.1.2",
        "AI-based courses in curricula",
        "Доля дисциплин с применением ИИ",
        "percent",
        [2, 4, 6, 8, 10],
        "1.80",
    ),
    (
        0,
        54,
        "1.5.2",
        "New non-formal education courses",
        "Новые курсы неформального образования",
        "count",
        [7, 8, 8, 9, 10],
        7,
    ),
    (
        0,
        54,
        "1.5.3",
        "Non-formal course participants",
        "Слушатели курсов неформального образования",
        "count",
        [150, 220, 290, 360, 430],
        137,
    ),
    (
        0,
        54,
        "1.6.2",
        "Undergraduates in dual education",
        "Студенты бакалавриата на дуальном обучении",
        "count",
        [30, 40, 50, 60, 70],
        None,
    ),
    (
        0,
        54,
        "1.6.3",
        "Student satisfaction with education",
        "Удовлетворённость качеством образования",
        "percent",
        [70, 75, 75, 80, 80],
        78,
    ),
    (
        0,
        54,
        "1.7.1",
        "Employment within one year of graduation",
        "Трудоустройство за первый год после выпуска",
        "percent",
        [90, 90, 90, 91, 92],
        92,
    ),
    (
        0,
        54,
        "1.7.2",
        "Graduates in leadership positions",
        "Выпускники на руководящих должностях",
        "count",
        [40, 45, 50, 55, 60],
        39,
    ),
    (
        1,
        56,
        "1.1.1",
        "National research grants in progress",
        "Реализуемые национальные гранты",
        "count",
        [20, 25, 30, 30, 35],
        23,
    ),
    (
        1,
        56,
        "1.1.2",
        "Eligible Q1–Q3 WoS/Scopus articles",
        "Статьи Q1–Q3 в WoS/Scopus по критериям стратегии",
        "count",
        [150, 160, 170, 180, 200],
        154,
    ),
    (
        1,
        57,
        "1.4.2",
        "Qualifying university start-ups",
        "Стартапы, соответствующие условиям стратегии",
        "count",
        [2, 2, 4, 4, 6],
        None,
    ),
    (
        1,
        57,
        "1.4.3",
        "Commercialisation projects in progress",
        "Реализуемые проекты коммерциализации",
        "count",
        [5, 7, 7, 7, 10],
        4,
    ),
    (
        2,
        62,
        "4.2.1",
        "Smart classrooms",
        "Доля Smart-аудиторий",
        "percent",
        [None, None, 30, 40, 100],
        None,
    ),
    (
        2,
        63,
        "4.3.1",
        "Residence halls with smart access",
        "Общежития с умным доступом",
        "count",
        [1, 2, 3, None, None],
        1,
    ),
    (
        2,
        63,
        "4.3.3",
        "Automate residence allocation and moves",
        "Автоматизация заселения и переселения",
        "stage",
        [2, 2, None, None, None],
        1,
    ),
    (
        2,
        63,
        "4.3.6",
        "Emergency notification coverage",
        "Охват системой экстренного оповещения",
        "percent",
        [20, 40, 60, 80, 100],
        24,
    ),
    (
        2,
        63,
        "4.3.7",
        "Student satisfaction with infrastructure",
        "Удовлетворённость инфраструктурой",
        "percent",
        [70, 75, 75, 80, 80],
        72,
    ),
    (
        2,
        0,
        "01",
        "Response time in days (demo)",
        "Срок ответа в днях (пример)",
        "count",
        [5, 4, 4, 3, 3],
        3,
    ),
]


class Command(BaseCommand):
    help = "Seed local examples without replacing edits. Each new login gets a random password."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Skip any database that already contains indicators.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get("if_empty") and KPI.objects.exists():
            self.stdout.write(
                "Existing project found. All data and passwords preserved."
            )
            return
        units = []
        for de, dr, ge, gr in GROUPS:
            units.append(
                (
                    Department.objects.get_or_create(en=de, defaults={"ru": dr})[0],
                    Goal.objects.get_or_create(en=ge, defaults={"ru": gr})[0],
                )
            )
        for group, page, local, en, ru, kind, targets, sample in DATA:
            unit, goal = units[group]
            code = ("ED", "RS", "CS")[group] + "-" + local if page else "SIM-01"
            indicator, new = KPI.objects.get_or_create(
                code=code,
                defaults=dict(
                    en=en,
                    ru=ru,
                    goal=goal,
                    department=unit,
                    kind=kind,
                    ceiling=100 if kind == "percent" else None,
                    direction="up" if page else "down",
                    source=f"§6.3 / {page} / {local}" if page else "SIM",
                ),
            )
            if new:
                for year, target in enumerate(targets, 2026):
                    row = Annual(
                        kpi=indicator,
                        year=year,
                        target=target,
                        actual=sample if year == 2026 else None,
                    )
                    if row.actual is not None:
                        row.published = row.actual
                        row.workflow = "approved"
                    row.full_clean()
                    row.save()
        for role in ["admin", "strategy", "unit", "management"]:
            if User.objects.filter(username=role).exists():
                continue
            password = secrets.token_urlsafe(12)
            if role == "admin":
                User.objects.create_superuser(
                    role, password=password, email=f"{role}@aitu.example"
                )
            else:
                user = User.objects.create_user(
                    role, password=password, email=f"{role}@aitu.example"
                )
                Profile.objects.create(
                    user=user,
                    role=role,
                    department=units[0][0] if role == "unit" else None,
                )
            self.stdout.write(f"{role}   {password}")
        self.stdout.write("Demo ready. Existing accounts and results were kept.")
