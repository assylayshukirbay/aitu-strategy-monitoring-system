"""Account and organisation management for the MTR interface."""

from django import forms
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .access import scope
from .models import Department, Profile
from .navigation import tr, roles
from .workflow import event


def administrator(request):
    if not request.user.is_superuser:
        raise PermissionDenied


@login_required
def directory(request, page):
    role, _ = scope(request.user)
    if page != "profile":
        administrator(request)
    context = dict(page=page, role=role)
    if page == "people":
        context["people"] = User.objects.select_related("profile__department").order_by(
            "username"
        )
    if page == "departments":
        context["units"] = Department.objects.annotate(total=Count("kpi")).order_by(
            "pk"
        )
    return render(request, "directory.html", context)


class Permissions(forms.Form):
    role = forms.ChoiceField()
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(), required=False
    )
    is_active = forms.BooleanField(required=False, initial=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].choices = [
            (k, s) for k, s in roles().items() if k != "admin"
        ]
        self.fields["role"].label = tr("Role", "Роль")
        self.fields["department"].label = tr(
            "Department (representatives only)", "Подразделение (для представителей)"
        )
        self.fields["is_active"].label = tr("Active account", "Активная учётная запись")

    def clean(self):
        values = super().clean()
        if values.get("role") == "unit":
            if not values.get("department"):
                self.add_error(
                    "department", tr("Select a department.", "Выберите подразделение.")
                )
        else:
            values["department"] = None
        return values


class CreateUser(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        address = self.cleaned_data["email"].strip()
        if address and User.objects.filter(email__iexact=address).exists():
            raise forms.ValidationError(
                tr("Email already registered.", "Адрес уже используется.")
            )
        return address


def summary(user, profile):
    return f"{profile.role} · {profile.department or '—'} · {'active' if user.is_active else 'disabled'}"


@login_required
@transaction.atomic
def account(request, pk=None):
    administrator(request)
    data = request.POST if request.method == "POST" else None
    initial = {}
    previous = ""
    if pk:
        user = get_object_or_404(
            User.objects.select_for_update(), pk=pk, is_superuser=False, is_staff=False
        )
        profile = get_object_or_404(Profile, user=user)
        initial = dict(
            role=profile.role,
            department=profile.department_id,
            is_active=user.is_active,
        )
        previous = summary(user, profile)
    create = None if pk else CreateUser(data)
    form = Permissions(data, initial=initial)
    if form.is_valid() and (pk or create.is_valid()):
        if not pk:
            user = create.save()
            profile = Profile(user=user)
        user.is_active = form.cleaned_data["is_active"]
        user.save(update_fields=["is_active"])
        profile.department = form.cleaned_data["department"]
        profile.role = form.cleaned_data["role"]
        profile.full_clean()
        profile.save()
        event(
            request,
            "access" if pk else "account",
            subject=user.username,
            before=previous,
            after=summary(user, profile),
        )
        messages.success(request, tr("Access saved", "Права сохранены"))
        return redirect("/people/")
    return render(
        request,
        "form.html",
        dict(
            page="people",
            role="admin",
            extra=create,
            form=form,
            title=user.username if pk else tr("New user", "Новый пользователь"),
        ),
    )


@login_required
@transaction.atomic
def department(request, pk=None):
    administrator(request)
    obj = get_object_or_404(Department, pk=pk) if pk else None
    previous = f"{obj.en} / {obj.ru}" if obj else ""
    Form = forms.modelform_factory(
        Department,
        fields=["en", "ru"],
        labels=dict(
            en=tr("English name", "Название на английском"),
            ru=tr("Russian name", "Название на русском"),
        ),
    )
    form = Form(request.POST if request.method == "POST" else None, instance=obj)
    if form.is_valid():
        names = form.cleaned_data
        if Department.objects.exclude(pk=pk).filter(en__iexact=names["en"]).exists():
            form.add_error(
                "en", tr("Name already exists.", "Название уже используется.")
            )
        else:
            obj = form.save()
            event(
                request,
                "department",
                subject=str(obj),
                before=previous,
                after=f"{obj.en} / {obj.ru}",
            )
            return redirect("/departments/")
    return render(
        request,
        "form.html",
        dict(
            page="departments",
            role="admin",
            form=form,
            title=tr("Department", "Подразделение"),
        ),
    )


@login_required
def password(request):
    role, _ = scope(request.user)
    form = PasswordChangeForm(
        request.user, request.POST if request.method == "POST" else None
    )
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        event(request, "password", subject=user.username)
        messages.success(request, tr("Password changed", "Пароль изменён"))
        return redirect("/profile/")
    return render(
        request,
        "form.html",
        dict(
            page="profile",
            role=role,
            title=tr("Change password", "Изменить пароль"),
            form=form,
        ),
    )
