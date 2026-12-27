"""MTR acceptance tests using only disposable local accounts and records."""

from io import BytesIO, StringIO
from secrets import token_urlsafe
import csv
import re
import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core import mail
from openpyxl import load_workbook
from monitoring.models import Annual, Department, Event, Profile

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="module", autouse=True)
def examples(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("seed_demo", stdout=StringIO())


@pytest.fixture
def act(client):
    def switch(name):
        client.force_login(User.objects.get(username=name))
        return client

    return switch


@pytest.fixture
def item():
    return Annual.objects.get(year=2026, kpi__code="ED-1.6.2")


def move(client, item, action, expected=302, **data):
    response = client.post(
        f"/item/{item.pk}/flow/{action}/", dict(version=item.version, **data)
    )
    assert response.status_code == expected
    item.refresh_from_db()


def enter(client, item, n):
    assert (
        client.post(
            f"/item/{item.pk}/actual/", dict(value=n, version=item.version)
        ).status_code
        == 302
    )
    item.refresh_from_db()


def test_return_resubmit_and_approve(act, item):
    unit = act("unit")
    enter(unit, item, 28)
    move(unit, item, "submit")
    reviewer = act("strategy")
    assert reviewer.get("/queue/").context["rows"] == [item]
    move(reviewer, item, "approve", 409)
    move(reviewer, item, "review")
    move(reviewer, item, "return", 400, note="  ")
    move(reviewer, item, "return", note="Check the count")
    unit = act("unit")
    assert b"Check the count" in unit.get(f"/item/{item.pk}/").content
    enter(unit, item, 31)
    move(unit, item, "submit")
    reviewer = act("strategy")
    move(reviewer, item, "review")
    move(reviewer, item, "approve")
    assert item.published == 31
    assert reviewer.get("/queue/").context["rows"] == []
    management = act("management")
    summary = management.get("/").context
    assert (summary["reported"], summary["met"]) == (16, 11)
    csvrows = list(
        csv.reader(
            StringIO(management.get("/export/?q=ED-1.6.2").content.decode("utf-8-sig"))
        )
    )
    assert csvrows[1][4:7] == ["30", "31", "Achieved"]
    assert list(
        Event.objects.filter(annual=item)
        .order_by("pk")
        .values_list("action", flat=True)
    ) == [
        "actual",
        "submit",
        "review",
        "return",
        "actual",
        "submit",
        "review",
        "approve",
    ]


def test_private_revision(act):
    item = Annual.objects.get(year=2026, kpi__code="ED-1.1.1")
    enter(act("unit"), item, 9987)
    reader = act("management")
    for path in ["/", "/reports/", "/kpis/", f"/item/{item.pk}/", "/export/"]:
        assert b"9987" not in reader.get(path).content
    assert reader.get("/reports/?q=ED-1.1.1").context["rows"][0].actual == 8
    assert reader.get("/history/").status_code == 403


def test_stale_post(act, item):
    unit = act("unit")
    enter(unit, item, 3)
    assert (
        unit.post(f"/item/{item.pk}/actual/", dict(version=0, value=4)).status_code
        == 409
    )
    item.refresh_from_db()
    assert item.actual == 3


def test_locked(act, item):
    unit = act("unit")
    enter(unit, item, 13)
    move(unit, item, "submit")
    assert unit.post(f"/item/{item.pk}/actual/", dict(value=14)).status_code == 409
    assert (
        act("strategy").post(f"/item/{item.pk}/target/", dict(value=20)).status_code
        == 409
    )


@pytest.mark.parametrize(
    "role,action",
    [
        ("strategy", "submit"),
        ("management", "approve"),
        ("unit", "review"),
        ("admin", "return"),
    ],
)
def test_forbidden_transition(act, item, role, action):
    move(act(role), item, action, 403)


def test_no_target(act, item):
    act("strategy").post(f"/item/{item.pk}/target/", {"value": ""})
    item.refresh_from_db()
    unit = act("unit")
    enter(unit, item, 0)
    move(unit, item, "submit", 409)


def test_reviewing_own_result(act, item):
    unit = act("unit")
    enter(unit, item, 31)
    move(unit, item, "submit")
    Profile.objects.filter(user__username="unit").update(
        role="strategy", department=None
    )
    move(unit, item, "review", 403)


def test_restricted_history(act, item):
    enter(act("unit"), item, 1)
    other = Annual.objects.get(year=2026, kpi__code="RS-1.1.1")
    act("strategy").post(f"/item/{other.pk}/target/", dict(value=2))
    unit = act("unit")
    assert b"RS-1.1.1" not in unit.get("/history/").content
    assert unit.get(f"/item/{other.pk}/").status_code == 404


def test_excel(act):
    resp = act("unit").get("/export/?format=xlsx&q=ED-1.1.2")
    book = load_workbook(BytesIO(resp.content))
    sheet = book.active
    assert sheet.max_row == 2 and sheet["A2"].value == "ED-1.1.2"
    assert sheet["E2"].value == 0.02 and sheet["F2"].value == pytest.approx(0.018)
    assert sheet["F2"].number_format == "0.00%"


def test_access_admin(act):
    c = act("admin")
    pw = token_urlsafe(15)
    data = dict(
        username="testunit", role="unit", password1=pw, password2=pw, is_active="on"
    )
    assert c.post("/people/new/", data).status_code == 200
    assert not User.objects.filter(username="testunit").exists()
    data["department"] = Department.objects.first().pk
    assert c.post("/people/new/", data).status_code == 302
    account = User.objects.get(username="testunit")
    assert account.profile.department_id == data["department"]
    assert c.post(f"/people/{account.pk}/", dict(role="management")).status_code == 302
    account.refresh_from_db()
    assert not account.is_active and account.profile.department_id is None
    assert not Event.objects.filter(after__contains=pw).exists()
    assert c.get(f"/people/{User.objects.get(username='admin').pk}/").status_code == 404


@pytest.mark.parametrize("role", ["unit", "strategy", "management"])
def test_account_protection(act, role):
    c = act(role)
    for path in [
        "/people/",
        "/departments/",
        "/roles/",
        "/people/new/",
        "/departments/new/",
    ]:
        assert c.get(path).status_code == 403


def test_password_reset(client):
    assert client.post("/reset/", {"email": "unit@aitu.example"}).status_code == 302
    link = re.search(r"/reset/[^/]+/[^/\s]+/", mail.outbox[0].body)[0]
    confirm = client.get(link).url
    pw = token_urlsafe(18)
    assert (
        client.post(confirm, dict(new_password1=pw, new_password2=pw)).status_code
        == 302
    )
    assert client.login(username="unit", password=pw)
    assert not client.get(link).context["validlink"]


def test_update_target(act):
    r = Annual.objects.get(year=2026, kpi__code="ED-1.1.1")
    act("strategy").post(f"/item/{r.pk}/target/", dict(value=20))
    r.refresh_from_db()
    assert r.workflow == "draft" and r.published is None and r.actual == 8


def test_compare_by_year(act):
    row = (
        act("management")
        .get("/reports/?year=2027&compare=2026&q=ED-1.1.1")
        .context["rows"][0]
    )
    assert row.previous == "8" and row.actual is None


def test_seed_idempotent(act, item):
    enter(act("unit"), item, 28)
    call_command("seed_demo", stdout=StringIO())
    item.refresh_from_db()
    assert (
        item.actual == 28 and item.workflow == "draft" and Annual.objects.count() == 90
    )


def test_russian_search(act):
    rows = act("unit").get("/kpis/", {"q": "студенты бакалавриата"}).context["rows"]
    assert any(row.kpi.code == "ED-1.6.2" for row in rows)


def test_relaunch_after_rename(act):
    d = Department.objects.get(en="Academic affairs")
    assert (
        act("admin")
        .post(
            f"/departments/{d.pk}/", {"en": "Academic department", "ru": "Департамент"}
        )
        .status_code
        == 302
    )
    call_command("seed_demo", if_empty=True, stdout=StringIO())
    assert (
        Department.objects.count() == 3
        and not Department.objects.filter(en="Academic affairs").exists()
    )


@pytest.mark.parametrize("role", ["unit", "management", "strategy", "admin"])
def test_role_landing_and_common_overview(act, role):
    client = act(role)
    page = client.get("/")
    assert page.status_code == 200
    assert page.templates[0].name == f"home/{role}.html"
    overview = client.get("/overview/").context
    assert len(overview["rows"]) == (8 if role == "unit" else 18)
    if role != "admin":
        assert "people" not in page.context


def test_admin_search_is_scoped_to_table(act):
    data = act("admin").get("/?role=unit&q=uni").context
    assert [person.username for person in data["people"]] == ["unit"]
    assert data["user_count"] == 4


def test_management_uses_all_indicators_as_denominator(act):
    manager = act("management")
    data = manager.get("/").context
    assert data["coverage"] == "83.3 %"
    assert data["attainment"] == "55.6 %"
    assert data["unmet"] == 5
    assert len(manager.get("/reports/?subset=deviations").context["rows"]) == 5


def test_submission_moves_between_workspaces(act, item):
    unit = act("unit")
    assert item in unit.get("/").context["tasks"]
    enter(unit, item, 28)
    move(unit, item, "submit")
    reviewer = act("strategy")
    assert reviewer.get("/").context["selected"] == [item]
    move(reviewer, item, "review")
    move(reviewer, item, "return", note="Please confirm the figure")
    assert reviewer.get("/?tab=returned").context["selected"] == [item]
    task = act("unit").get("/").context["tasks"][0]
    assert task == item and task.reason == "Please confirm the figure"
    assert act("management").get("/").context["reported"] == 15
