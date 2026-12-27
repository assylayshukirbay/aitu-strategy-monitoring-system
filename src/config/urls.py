from django.contrib import admin
from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from django.views.i18n import set_language
from monitoring import views as v

urlpatterns = [
    path("admin/", admin.site.urls),
    path("language/", set_language),
    path(
        "login/",
        LoginView.as_view(template_name="login.html", redirect_authenticated_user=True),
        name="login",
    ),
    path("logout/", LogoutView.as_view()),
    path("", v.index, {"page": "landing"}),
    path("overview/", v.index),
    path("kpis/", v.index, {"page": "kpis"}),
    path("reports/", v.index, {"page": "reports"}),
    path("export/", v.index, {"page": "export"}),
    path("item/<int:pk>/", v.detail),
    path("item/<int:pk>/<str:field>/", v.change),
    path("new/<str:entity>/", v.new),
    path("discard/<int:pk>/", v.discard),
    path("edit/<int:pk>/", v.new, {"entity": "kpi"}),
]

from django.contrib.auth import views as auth
from monitoring import accounts, notifications, workflow

urlpatterns += [
    path("notifications/", notifications.history),
    path("notifications/panel/", notifications.panel),
    path("notifications/read-all/", notifications.mark_all),
    path("notifications/<int:pk>/open/", notifications.open_notice),
    path("goals/", v.index, {"page": "goals"}),
    path("goals/<int:pk>/edit/", v.new, {"entity": "goal"}),
    path("queue/", v.index, {"page": "queue"}),
    path("history/", v.history),
    path("item/<int:pk>/flow/<str:action>/", workflow.transition),
    path("people/new/", accounts.account),
    path("people/<int:pk>/", accounts.account),
    path("departments/new/", accounts.department),
    path("departments/<int:pk>/", accounts.department),
    path("profile/password/", accounts.password),
    path(
        "reset/",
        auth.PasswordResetView.as_view(
            template_name="reset.html",
            email_template_name="reset_email.txt",
            subject_template_name="subject.txt",
        ),
        name="password_reset",
    ),
    path(
        "reset/sent/",
        auth.PasswordResetDoneView.as_view(template_name="sent.html"),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(template_name="confirm.html"),
        name="password_reset_confirm",
    ),
    path(
        "reset/complete/",
        auth.PasswordResetCompleteView.as_view(template_name="complete.html"),
        name="password_reset_complete",
    ),
]
for section in ("profile", "people", "roles", "departments"):
    urlpatterns.append(path(f"{section}/", accounts.directory, {"page": section}))
