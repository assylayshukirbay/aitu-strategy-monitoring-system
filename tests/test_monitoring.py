from io import StringIO
import csv
import pytest
from django.core.management import call_command
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from monitoring.models import Annual, KPI
from monitoring.rules import outcome, validate_value


@pytest.mark.parametrize(
    "kind,rule,target,actual,expected",
    [
        ("count", "up", 10, 11, "met"),
        ("count", "up", 10, 10, "met"),
        ("count", "up", 10, 9, "miss"),
        ("count", "down", 5, 6, "miss"),
        ("count", "down", 5, 5, "met"),
        ("count", "down", 5, 3, "met"),
        ("count", "up", 0, 0, "met"),
        ("count", "up", 10, 0, "miss"),
        ("count", "up", None, 0, "no_target"),
        ("percent", "up", 70, None, "missing"),
        ("percent", "up", 70, 69.9, "miss"),
        ("percent", "down", 25, 24, "met"),
        ("stage", "up", 2, 0, "pending"),
        ("stage", "up", 2, 1, "active"),
        ("stage", "up", 2, 2, "done"),
        ("stage", "up", None, None, "no_target"),
    ],
)
def test_status(kind, rule, target, actual, expected):
    assert outcome(kind, rule, target, actual) == expected


@pytest.mark.parametrize(
    "kind,n,ceiling,ok",
    [
        ("count", 1.2, None, False),
        ("percent", 101, 100, False),
        ("percent", 120, 150, True),
        ("count", -1, None, False),
        ("stage", 3, None, False),
        ("count", None, None, True),
    ],
)
def test_range(kind, n, ceiling, ok):
    assert validate_value(kind, n, ceiling) == ok


@pytest.fixture(scope="module")
def seed(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("seed_demo", stdout=StringIO())


@pytest.fixture
def login(db, seed, client):
    def use(name):
        client.force_login(User.objects.get(username=name))
        return client

    return use


@pytest.mark.parametrize(
    "name,code,field,value,http",
    [
        ("unit", "ED-1.1.1", "actual", "10", 302),
        ("unit", "ED-1.1.1", "target", "10", 403),
        ("unit", "RS-1.1.1", "actual", "10", 404),
        ("unit", "CS-4.3.3", "actual", "2", 404),
        ("strategy", "ED-1.1.1", "target", "20", 302),
        ("strategy", "ED-1.1.1", "actual", "10", 403),
        ("management", "ED-1.1.1", "target", "1", 403),
        ("management", "RS-1.1.1", "actual", "2", 403),
        ("admin", "ED-1.1.1", "actual", "2", 403),
        ("admin", "ED-1.1.1", "target", "2", 403),
        ("strategy", "CS-4.3.3", "target", "2", 302),
        ("unit", "ED-1.1.1", "actual", "0", 302),
        ("unit", "ED-1.1.1", "actual", "1.25", 200),
        ("unit", "ED-1.1.2", "actual", "110", 200),
    ],
)
def test_write(login, name, code, field, value, http):
    a = Annual.objects.get(year=2026, kpi__code=code)
    old = getattr(a, field)
    response = login(name).post(f"/item/{a.pk}/{field}/", {"value": value})
    assert response.status_code == http
    a.refresh_from_db()
    if http == 302:
        assert getattr(a, field) == int(value) and a.author.username == name
    else:
        assert getattr(a, field) == old


@pytest.mark.parametrize(
    "year,dept",
    [(2026, "Research office"), (2027, "Academic affairs"), (2030, "Campus services")],
)
def test_report(login, year, dept):
    c = login("management")
    qs = Annual.objects.filter(year=year, kpi__department__en=dept)
    args = dict(year=year, department=qs.first().kpi.department_id)
    data = list(
        csv.reader(StringIO(c.get("/export/", args).content.decode("utf-8-sig")))
    )[1:]
    assert [x[0] for x in data] == [r.kpi.code for r in qs]
    assert [x[4:6] for x in data] == [[r.plan, r.fact] for r in qs]
    resp = c.get("/", args)
    assert resp.context["reported"] == qs.filter(actual__isnull=False).count()
    assert resp.context["met"] == sum(r.status in ("met", "done") for r in qs)
    assert resp.context["missing"] == qs.filter(actual__isnull=True).count()
    assert [x[6] for x in data] == [r.label for r in resp.context["rows"]]


def test_scope(login):
    c = login("unit")
    assert b"RS-1.1.1" not in c.get("/export/").content
    assert c.get("/new/kpi/").status_code == 403
    assert c.get("/admin/").status_code == 302
    assert login("admin").get("/admin/").status_code == 200


def test_auth(login):
    c = login("management")
    c.post("/logout/")
    assert c.get("/").status_code == 302
    assert c.get("/export/").status_code == 302
    u = User.objects.get(username="management")
    from secrets import token_urlsafe

    password = token_urlsafe()
    u.set_password(password)
    u.save()
    assert (
        c.post("/login/", dict(username="management", password=password)).status_code
        == 302
    )
    assert c.get("/").status_code == 200


def test_unique(login):
    assert Annual.objects.count() == 90
    with pytest.raises(IntegrityError), transaction.atomic():
        Annual.objects.create(kpi=KPI.objects.first(), year=2026)


def test_create(login):
    c = login("strategy")
    goal = KPI.objects.first().goal
    assert c.post("/new/goal/", {"en": "Skills", "ru": "Навыки"}).status_code == 302
    args = dict(
        en="Review",
        ru="Проверка",
        code="TEST-UNIQUE",
        kind="count",
        direction="up",
        goal=goal.pk,
        department=KPI.objects.first().department_id,
    )
    assert c.post("/new/kpi/", args).status_code == 302
    assert Annual.objects.filter(kpi__code="TEST-UNIQUE").count() == 5
    assert (
        c.get("/kpis/", {"q": "TEST-UNIQUE"}).context["rows"][0].kpi.code
        == "TEST-UNIQUE"
    )

    obj = KPI.objects.get(code="TEST-UNIQUE")
    assert (
        c.post(f"/edit/{obj.pk}/", {"en": "New draft", "ru": "Черновик"}).status_code
        == 302
    )
    obj.refresh_from_db()
    assert obj.en == "New draft"
    url = f"/discard/{obj.pk}/"
    assert c.get(url).status_code == 200 and KPI.objects.filter(pk=obj.pk).exists()
    assert c.post(url, {"confirm": "yes"}).status_code == 302
    assert not KPI.objects.filter(pk=obj.pk).exists()


def test_preserve(login):
    k = KPI.objects.get(code="ED-1.1.1")
    url = f"/discard/{k.pk}/"
    assert login("unit").post(url, {"confirm": "yes"}).status_code == 403
    assert login("strategy").post(url, {"confirm": "yes"}).status_code == 409
    assert k.years.count() == 5


def test_language(login):
    c = login("unit")
    c.post("/language/", {"language": "ru"})
    assert "Реестр KPI" in c.get("/kpis/").content.decode()


def test_milestone(login):
    c = login("unit")
    a = Annual.objects.get(kpi__code="CS-4.3.3", year=2026)
    u = User.objects.get(username="unit")
    u.profile.department = a.kpi.department
    u.profile.save()
    assert c.post(f"/item/{a.pk}/actual/", {"value": "2"}).status_code == 302
    a.refresh_from_db()
    assert a.status == "done" and a.delta == "—"
