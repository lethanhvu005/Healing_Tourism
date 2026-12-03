"""Collect static assets without deployment credentials or database access."""
from .base import *  # noqa: F401,F403
STORAGES = {'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
            'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'}}
