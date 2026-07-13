import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pisces_business.settings.dev")

application = get_asgi_application()
