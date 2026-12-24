"""Production WSGI entrypoint: `gunicorn -w 4 -b 127.0.0.1:8000 wsgi:app`."""
import os

from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "production"))