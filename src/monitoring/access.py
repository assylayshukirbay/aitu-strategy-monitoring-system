from django.shortcuts import get_object_or_404
from django.core.exceptions import PermissionDenied
from .models import Annual, Profile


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
