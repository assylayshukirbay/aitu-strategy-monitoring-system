from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import get_language
from django.core.exceptions import ValidationError
from .rules import display, outcome, validate_value


class Bilingual(models.Model):
    en = models.CharField(max_length=150)
    ru = models.CharField(max_length=150)

    class Meta:
        abstract = True

    def __str__(self):
        return self.ru if get_language() == "ru" else self.en


class Department(Bilingual):
    pass


class Goal(Bilingual):
    pass


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=15,
        choices=[
            ("strategy", "Strategy"),
            ("unit", "Department"),
            ("management", "Management"),
        ],
    )
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, null=True, blank=True
    )

    def clean(self):
        if self.role == "unit" and not self.department_id:
            raise ValidationError("Assign a department to the unit representative.")


class KPI(Bilingual):
    code = models.CharField(max_length=32, unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    goal = models.ForeignKey(Goal, on_delete=models.PROTECT)
    kind = models.CharField(
        max_length=12,
        choices=[("count", "Count"), ("percent", "Percentage"), ("stage", "Milestone")],
    )
    direction = models.CharField(
        max_length=5, choices=[("up", "Minimum"), ("down", "Maximum")]
    )
    ceiling = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    source = models.CharField(max_length=90, blank=True)

    def clean(self):
        if self.ceiling is not None and (self.kind != "percent" or self.ceiling <= 0):
            raise ValidationError(
                "A positive upper bound only applies to percentage indicators."
            )
        if self.kind == "stage" and self.direction != "up":
            raise ValidationError("Milestones track completion.")


class Annual(models.Model):
    kpi = models.ForeignKey(KPI, on_delete=models.PROTECT, related_name="years")
    year = models.PositiveSmallIntegerField()
    target = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    actual = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    # The last published result remains visible while a revision is reviewed.
    published = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    workflow = models.CharField(
        max_length=12,
        default="empty",
        choices=[
            ("empty", "Empty"),
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("review", "Under review"),
            ("returned", "Returned"),
            ("approved", "Approved"),
        ],
    )
    version = models.PositiveIntegerField(default=0)
    submitter = models.ForeignKey(
        User, null=True, blank=True, related_name="+", on_delete=models.SET_NULL
    )
    author = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["kpi", "year"], name="one_year"),
            models.CheckConstraint(
                condition=models.Q(year__gte=2026, year__lte=2030),
                name="strategy_period",
            ),
        ]
        ordering = ["kpi__code", "year"]

    def clean(self):
        for value in (self.target, self.actual):
            if not validate_value(self.kpi.kind, value, self.kpi.ceiling):
                raise ValidationError("Invalid value")
        if self.kpi.kind == "stage" and self.target not in (None, 2):
            raise ValidationError("Expected milestone target: completed")

    @property
    def status(self):
        return outcome(self.kpi.kind, self.kpi.direction, self.target, self.actual)

    def fmt(self, v):
        return display(self.kpi.kind, v, get_language() == "ru")

    @property
    def plan(self):
        return self.fmt(self.target)

    @property
    def fact(self):
        return self.fmt(self.actual)

    @property
    def delta(self):
        if self.kpi.kind == "stage" or self.actual is None or self.target is None:
            return "—"
        return display("count", self.actual - self.target) + (
            (" п.п." if get_language() == "ru" else " pp")
            if self.kpi.kind == "percent"
            else ""
        )

    @property
    def published_fact(self):
        return self.fmt(self.published)

    @property
    def locked(self):
        return self.workflow in ("submitted", "review")


class Event(models.Model):
    """An append-only record of an action in the monitoring application."""

    annual = models.ForeignKey(Annual, null=True, blank=True, on_delete=models.SET_NULL)
    actor = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    department = models.ForeignKey(Department, null=True, on_delete=models.SET_NULL)
    subject = models.CharField(max_length=240)
    action = models.CharField(max_length=32)
    before = models.TextField(blank=True)
    after = models.TextField(blank=True)
    note = models.CharField(max_length=800, blank=True)
    time = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-time", "-pk"]


class Notification(models.Model):
    """A personal receipt for an event. Reading it does not affect the workflow."""

    recipient = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=15)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-event_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "event"], name="one_receipt_per_user"
            )
        ]
        indexes = [
            models.Index(fields=["recipient", "role", "read_at"], name="inbox_by_user")
        ]
