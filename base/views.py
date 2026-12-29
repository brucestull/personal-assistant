# base/views.py

from django.http import HttpResponse


def health_check(request):
    """
    Answer "ok" while the web process is running.

    Docker and Traefik ask for this page often, so it doesn't use the database or
    the session. Maintenance mode lets it through, see `config/middleware.py`.
    """
    return HttpResponse("ok", content_type="text/plain")
