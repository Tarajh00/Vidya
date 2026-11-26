"""Start this copy of Vidya and open its exact local address."""
import argparse
import secrets
import os
from pathlib import Path
import webbrowser
from wsgiref.simple_server import make_server

os.chdir(Path(__file__).resolve().parent)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "learning_log.settings")

import django
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    # Keep local sessions valid when the launcher restarts.
    key_file = Path('.vidya-local-key')
    try:
        with key_file.open('x') as stream:
            stream.write(secrets.token_urlsafe(64))
    except FileExistsError:
        pass
    os.environ.setdefault('DJANGO_SECRET_KEY', key_file.read_text())
    django.setup()
    call_command("migrate", interactive=False, verbosity=0)
    app = StaticFilesHandler(get_wsgi_application())
    try:
        server = make_server("127.0.0.1", 8017, app)
    except OSError:
        server = make_server("127.0.0.1", 0, app)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/Home/"
        print(f"Vidya | My study desk\n{url}\nKeep this window open while using Vidya.", flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()


