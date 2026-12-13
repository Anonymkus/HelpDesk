from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", auth_views.LoginView.as_view(
        template_name="desk/login.html", authentication_form=LoginForm,
        redirect_authenticated_user=True,
    ), name="login"),
    path("register/", views.register, name="register"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("tickets/", views.my_tickets, name="my_tickets"),
    path("tickets/new/", views.create_ticket, name="create_ticket"),
    path("tickets/<int:pk>/", views.ticket_detail, name="ticket_detail"),
    path("tickets/<int:pk>/comment/", views.add_comment, name="add_comment"),
    path("staff/", views.staff_dashboard, name="staff_dashboard"),
    path("staff/tickets/", views.staff_tickets, name="staff_tickets"),
    path("staff/tickets/<int:pk>/update/", views.update_ticket, name="update_ticket"),
]
