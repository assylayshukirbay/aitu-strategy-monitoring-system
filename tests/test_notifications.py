"""Notification privacy, account access and KPI workflow checks."""

from io import StringIO
from secrets import token_urlsafe

import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client

from monitoring.models import Annual, Department, Notification, Profile

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="module", autouse=True)
def seed(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("seed_demo", stdout=StringIO())


@pytest.fixture
def visit():
    def login(username):
        c = Client()
        c.force_login(User.objects.get(username=username))
        return c

    return login


@pytest.fixture
def submitted(visit):
    unit = visit("unit")
    item = Annual.objects.get(year=2026, kpi__code="ED-1.6.2")
    url = f"/item/{item.pk}/"
    assert (
        unit.post(url + "actual/", {"value": 28, "version": item.version}).status_code
        == 302
    )
    item.refresh_from_db()
    assert unit.post(url + "flow/submit/", {"version": item.version}).status_code == 302
    return url


@pytest.mark.parametrize("name", ["unit", "strategy", "management", "admin"])
def test_header_and_admin_entry(visit, name):
    client = visit(name)
    html = client.get("/").content
    assert b'id="notifications"' in html
    assert (b'href="/admin/"' in html) == (name == "admin")
    assert client.get("/notifications/").context["unread"] == 0
    assert client.get("/notifications/panel/").status_code == 200


def test_per_user_read_status_and_queue(visit, submitted):
    staff = visit("strategy")
    receipt = Notification.objects.get(recipient__username="strategy")
    url = f"/notifications/{receipt.pk}/open/"
    assert staff.get(url).status_code == 405
    assert staff.get("/notifications/read-all/").status_code == 405
    assert visit("admin").post(url).status_code == 404
    visit("unit").post("/notifications/read-all/")
    assert staff.get("/notifications/").context["unread"] == 1
    assert staff.post(url).url == submitted
    response = staff.get("/")
    assert response.context["unread"] == 0 and response.context["queue_count"] == 1
    assert staff.get("/notifications/").context["notices"].paginator.count == 1


def test_approved_updates_report_only_on_publication(visit, submitted):
    manager = visit("management")
    staff = visit("strategy")
    assert staff.post(submitted + "flow/review/").status_code == 302
    assert manager.get("/").context["unread"] == 0
    assert staff.post(submitted + "flow/approve/").status_code == 302
    receipt = Notification.objects.get(recipient__username="management")
    assert (
        manager.post(f"/notifications/{receipt.pk}/open/").url == "/reports/?year=2026"
    )
    unit = visit("unit")
    assert unit.get("/").context["unread"] == 2
    assert unit.post("/notifications/read-all/").status_code == 302
    assert unit.get("/").context["unread"] == 0
    assert staff.get("/").context["unread"] == 1


def test_return_and_department_change(visit, submitted):
    other = Department.objects.exclude(
        pk=User.objects.get(username="unit").profile.department_id
    ).first()
    user = User.objects.create_user("other")
    Profile.objects.create(user=user, role="unit", department=other)
    staff = visit("strategy")
    staff.post(submitted + "flow/review/")
    assert (
        staff.post(submitted + "flow/return/", dict(note="Check totals")).status_code
        == 302
    )
    assert visit("other").get("/").context["unread"] == 0
    unit = visit("unit")
    row = Notification.objects.get(recipient__username="unit", event__action="return")
    assert b"returned for revision" in unit.get("/notifications/panel/").content
    Profile.objects.filter(user__username="unit").update(department=other)
    assert unit.get("/").context["unread"] == 0
    assert unit.post(f"/notifications/{row.pk}/open/").status_code == 404


def test_access_changes(visit):
    admin = visit("admin")
    pw = token_urlsafe(20)
    params = dict(
        username="reader", role="management", is_active="on", password1=pw, password2=pw
    )
    assert admin.post("/people/new/", params).status_code == 302
    user = User.objects.get(username="reader")
    assert (
        admin.post(
            f"/people/{user.pk}/", dict(role="strategy", is_active="on")
        ).status_code
        == 302
    )
    html = admin.get("/notifications/panel/").content
    assert (
        b"User access changed" in html and b"reader" in html and pw.encode() not in html
    )
    assert visit("reader").get("/").context["unread"] == 0
    assert admin.get("/").context["unread"] == 2


def test_authentication_and_csrf(client, submitted):
    assert client.get("/notifications/").status_code == 302
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(User.objects.get(username="strategy"))
    assert strict.post("/notifications/read-all/").status_code == 403
