from django.conf import settings
from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField("Название", max_length=80, unique=True)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return self.name


class Ticket(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        ACCEPTED = "accepted", "Принята"
        WORKING = "working", "В работе"
        WAITING = "waiting", "Ожидает ответа"
        DONE = "done", "Выполнена"
        CLOSED = "closed", "Закрыта"

    class Priority(models.TextChoices):
        LOW = "low", "Низкий"
        MEDIUM = "medium", "Средний"
        HIGH = "high", "Высокий"
        CRITICAL = "critical", "Критический"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets"
    )
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="tickets")
    title = models.CharField("Название заявки", max_length=140)
    description = models.TextField("Описание проблемы", max_length=5000)
    status = models.CharField("Статус", max_length=12, choices=Status, default=Status.NEW)
    priority = models.CharField("Приоритет", max_length=12, choices=Priority, default=Priority.MEDIUM)
    reported_on = models.DateField("Дата создания", default=timezone.localdate)
    created_at = models.DateTimeField("Время регистрации", auto_now_add=True)

    class Meta:
        ordering = ("-reported_on", "-created_at", "-pk")
        indexes = [models.Index(fields=["owner", "-reported_on"])]

    @property
    def number(self):
        return f"HD-{self.pk:04d}"

    def __str__(self):
        return f"{self.number} {self.title}"


class Comment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ticket_comments"
    )
    body = models.TextField("Сообщение", max_length=3000)
    created_at = models.DateTimeField("Отправлено", auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")
