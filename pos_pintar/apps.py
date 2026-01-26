from django.apps import AppConfig


class PosPintarConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'pos_pintar'

    def ready(self):
        import pos_pintar.signals