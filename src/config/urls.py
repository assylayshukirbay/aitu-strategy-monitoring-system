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
    path("", v.index),
    path("kpis/", v.index, {"page": "kpis"}),
    path("reports/", v.index, {"page": "reports"}),
    path("export/", v.index, {"page": "export"}),
    path("item/<int:pk>/", v.detail),
    path("item/<int:pk>/<str:field>/", v.change),
    path("new/<str:entity>/", v.new),
    path("discard/<int:pk>/", v.discard),
    path("edit/<int:pk>/", v.new, {"entity": "kpi"}),
]
