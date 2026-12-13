from django.apps import AppConfig
from django.db.backends.signals import connection_created


def register_casefold(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        connection.connection.create_function(
            "HELPDESK_CASEFOLD", 1, str.casefold, deterministic=True
        )


class DeskConfig(AppConfig):
    name = "desk"

    def ready(self):
        connection_created.connect(register_casefold)
