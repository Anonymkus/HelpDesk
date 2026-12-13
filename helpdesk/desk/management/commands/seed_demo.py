from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from desk.demo import DEMO_ACCOUNTS, DEMO_PASSWORD
from desk.models import Category, Comment, Ticket


class Command(BaseCommand):
    help = "Заполняет отдельную демонстрационную базу."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEMO_MODE or not settings.DEBUG:
            raise CommandError("Команда требует HELPDESK_DEMO=1 и локальный режим DEBUG.")

        def demo_user(username, first, last, staff=False):
            user, created = User.objects.get_or_create(username=username, defaults={
                "first_name": first, "last_name": last, "email": f"{username}@example.test",
                "is_staff": staff,
            })
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            return user, created

        client, fresh = demo_user(DEMO_ACCOUNTS["user"], "Анна", "Соколова")
        admin, _ = demo_user(DEMO_ACCOUNTS["staff"], "Алексей", "Волков", staff=True)
        other, _ = demo_user("ivan", "Иван", "Орлов")
        if not fresh:
            return
        categories = list(Category.objects.all())
        sample = [
            (client, 0, "Не подключается рабочий VPN", "Клиент останавливается на этапе подключения. Ошибка повторяется после перезапуска.", "working", "high"),
            (client, 1, "Смена почты в личном кабинете", "Нужно обновить адрес, потому что старый корпоративный ящик больше недоступен.", "waiting", "medium"),
            (other, 2, "Ошибка при сохранении отчёта", "При сохранении отчёта форма зависает и результат пропадает.", "new", "critical"),
            (client, 3, "Как настроить уведомления?", "Хочу получать уведомления о новых комментариях на рабочий адрес.", "done", "low"),
            (other, 0, "Подключение сетевого принтера", "Нужна помощь с установкой драйвера на рабочем месте.", "accepted", "medium"),
            (client, 2, "Не открывается вложение", "Документ из отчёта открывается пустой страницей.", "closed", "medium"),
            (other, 4, "Запрос на доступ к общей папке", "На новом рабочем месте не открывается папка отдела.", "working", "high"),
            (client, 0, "Ноутбук не видит второй монитор", "При подключении через док-станцию второй экран не появляется.", "new", "medium"),
        ]
        for offset, (owner, category, title, description, status, priority) in enumerate(sample):
            ticket = Ticket.objects.create(
                owner=owner, category=categories[category], title=title, description=description,
                status=status, priority=priority, reported_on=timezone.localdate() - timedelta(days=offset),
            )
            if offset == 0:
                Comment.objects.create(ticket=ticket, author=client, body="Проверила через мобильный интернет, ошибка такая же.")
                Comment.objects.create(ticket=ticket, author=admin, body="Спасибо за уточнение. Проверю подключение и сообщу результат здесь.")
        self.stdout.write(self.style.SUCCESS("Демонстрационная база готова."))
