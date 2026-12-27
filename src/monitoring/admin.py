from django.contrib import admin
from .models import Department, Profile

admin.site.register(Department)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "department")


# Regular administration is available at /people/. Reserve the low-level
# Django console for explicitly provisioned superusers.
admin.site.has_permission = (
    lambda request: request.user.is_active and request.user.is_superuser
)
