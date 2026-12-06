from django.conf import settings


def authentication(request):
    return {"google_enabled": settings.GOOGLE_OAUTH_ENABLED}
