import re
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Func, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from .forms import (
    CommentForm, ProfileForm, RegistrationForm, TicketFilter, TicketForm, TicketUpdateForm,
)
from .models import Ticket

def staff_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapped


def ticket_scope(user):
    queryset = Ticket.objects.select_related("owner", "category")
    return queryset if user.is_staff else queryset.filter(owner=user)


def ticket_list(request, queryset, admin=False):
    form = TicketFilter(request.GET)
    if form.is_valid():
        data = form.cleaned_data
        if query := data["q"]:
            condition = Q(search_title__contains=query.casefold())
            if number := re.fullmatch(r"(?:HD-?|#)?([0-9]{1,19})", query, re.IGNORECASE):
                pk = int(number[1])
                if pk <= 9223372036854775807:
                    condition |= Q(pk=pk)
            queryset = queryset.annotate(
                search_title=Func("title", function="HELPDESK_CASEFOLD")
            ).filter(condition)
        for field in ("status", "category", "priority"):
            if value := data[field]:
                queryset = queryset.filter(**{field: value})
        if data["sort"] == "oldest":
            queryset = queryset.order_by("reported_on", "created_at", "pk")
    page = Paginator(queryset, 12).get_page(request.GET.get("page"))
    return render(request, "desk/ticket_list.html", {
        "filter_form": form, "page": page, "admin_list": admin,
        "section": "staff_tickets" if admin else "my_tickets",
    })


@login_required
def home(request):
    if request.user.is_staff:
        return redirect("staff_dashboard")
    own = ticket_scope(request.user)
    summary = own.aggregate(
        total=Count("id"),
        active=Count("id", filter=~Q(status__in=[Ticket.Status.DONE, Ticket.Status.CLOSED])),
        resolved=Count("id", filter=Q(status__in=[Ticket.Status.DONE, Ticket.Status.CLOSED])),
    )
    return render(request, "desk/home.html", {
        "section": "home", "summary": summary, "tickets": own[:5],
    })


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        messages.success(request, "Аккаунт создан.")
        return redirect("home")
    return render(request, "desk/register.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def profile(request):
    form = ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Профиль обновлён.")
        return redirect("profile")
    return render(request, "desk/profile.html", {"form": form, "section": "profile"})


@login_required
def my_tickets(request):
    if request.user.is_staff:
        return redirect("staff_tickets")
    return ticket_list(request, ticket_scope(request.user))


@login_required
@require_http_methods(["GET", "POST"])
def create_ticket(request):
    form = TicketForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.owner = request.user
        ticket.save()
        messages.success(request, f"Заявка {ticket.number} создана.")
        return redirect("ticket_detail", pk=ticket.pk)
    return render(request, "desk/ticket_new.html", {"form": form, "section": "my_tickets"})


def detail_response(request, ticket, *, comment_form=None, update_form=None, status=200):
    return render(request, "desk/ticket_detail.html", {
        "ticket": ticket,
        "thread": ticket.comments.select_related("author"),
        "comment_form": comment_form if comment_form is not None else CommentForm(),
        "update_form": (update_form if update_form is not None else TicketUpdateForm(instance=ticket))
        if request.user.is_staff else None,
        "section": "staff_tickets" if request.user.is_staff else "my_tickets",
    }, status=status)


@login_required
def ticket_detail(request, pk):
    return detail_response(request, get_object_or_404(ticket_scope(request.user), pk=pk))


@login_required
@require_POST
def add_comment(request, pk):
    ticket = get_object_or_404(ticket_scope(request.user), pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.ticket = ticket
        comment.author = request.user
        comment.save()
        messages.success(request, "Сообщение отправлено.")
        return redirect(reverse("ticket_detail", args=[pk]) + "#conversation")
    return detail_response(request, ticket, comment_form=form, status=400)


@staff_required
@require_POST
def update_ticket(request, pk):
    ticket = get_object_or_404(ticket_scope(request.user), pk=pk)
    form = TicketUpdateForm(request.POST, instance=ticket)
    if form.is_valid():
        if form.changed_data:
            ticket.save(update_fields=form.changed_data)
            messages.success(request, "Параметры заявки сохранены.")
        return redirect("ticket_detail", pk=pk)
    ticket.refresh_from_db()
    return detail_response(request, ticket, update_form=form, status=400)


@staff_required
def staff_tickets(request):
    return ticket_list(request, ticket_scope(request.user), admin=True)


@staff_required
def staff_dashboard(request):
    tickets = ticket_scope(request.user)
    counters = tickets.aggregate(
        total=Count("id"),
        high=Count("id", filter=Q(priority=Ticket.Priority.HIGH)),
        critical=Count("id", filter=Q(priority=Ticket.Priority.CRITICAL)),
        **{code: Count("id", filter=Q(status=code)) for code, _ in Ticket.Status.choices},
    )
    status_rows = [
        {"label": label, "code": code, "count": counters[code],
         "percent": round(counters[code] * 100 / counters["total"]) if counters["total"] else 0}
        for code, label in Ticket.Status.choices
    ]
    return render(request, "desk/dashboard.html", {
        "section": "staff_dashboard", "counters": counters, "status_rows": status_rows,
        "tickets": tickets[:5], "admin_list": True,
    })


def permission_denied(request, exception):
    return render(request, "desk/error.html", {
        "code": 403, "heading": "Доступ ограничен", "detail": "Эта страница доступна администратору.",
    }, status=403)


def not_found(request, exception):
    return render(request, "desk/error.html", {
        "code": 404, "heading": "Страница не найдена",
        "detail": "Проверьте адрес или вернитесь на главную.",
    }, status=404)
