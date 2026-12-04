import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crypto50.settings")

application = get_wsgi_application()

# алиас для Vercel/@vercel/python
app = application
