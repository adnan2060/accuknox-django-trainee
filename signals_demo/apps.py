from django.apps import AppConfig


class SignalsDemoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "signals_demo"

    def ready(self):
        # Importing the module is what registers the signal handlers.
        from . import signals  # noqa: F401
