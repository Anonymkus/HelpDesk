from django.urls import include, path

urlpatterns = [path("", include("desk.urls"))]

handler403 = "desk.views.permission_denied"
handler404 = "desk.views.not_found"
