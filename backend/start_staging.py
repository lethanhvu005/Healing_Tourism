"""One-time bootstrap for a single staging web instance without a release shell.

Use `python start_staging.py` as Docker Command, then restore the image's default
CMD after the initial database migrations succeed. Never use for production.
"""
import os
from pathlib import Path
import subprocess
import sys


def main():
    if os.environ.get('DEPLOYMENT_STAGE') != 'staging' or os.environ.get('DJANGO_SETTINGS_MODULE') != 'config.settings.prod':
        print('Staging bootstrap requires DEPLOYMENT_STAGE=staging and DJANGO_SETTINGS_MODULE=config.settings.prod.', file=sys.stderr)
        return 1
    os.chdir(Path(__file__).resolve().parent)
    for command in (['check', '--deploy', '--fail-level', 'WARNING'], ['migrate', '--noinput']):
        print('Staging bootstrap: ' + command[0], flush=True)
        result = subprocess.run([sys.executable, 'manage.py', *command], check=False)
        if result.returncode:
            print('Staging bootstrap failed; web server was not started.', file=sys.stderr)
            return result.returncode
    print('Staging bootstrap complete; starting Gunicorn.', flush=True)
    os.execvp('gunicorn', ['gunicorn', 'config.wsgi:application', '--config', 'gunicorn.conf.py'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
