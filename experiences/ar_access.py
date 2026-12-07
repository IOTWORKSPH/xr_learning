"""Expiring bearer URLs for native AR apps that cannot use browser cookies."""
from urllib.parse import urlencode

from django.core import signing
from django.urls import reverse

AR_TOKEN_SALT = 'xr-learning.native-ar-model.v1'
AR_TOKEN_MAX_AGE = 30 * 60


def native_model_url(request, lesson, asset):
    token = signing.dumps({
        'asset': str(asset.pk), 'viewer': request.user.pk,
        'revision': lesson.updated_at.isoformat(), 'published': lesson.is_published,
    }, salt=AR_TOKEN_SALT, compress=True)
    return request.build_absolute_uri(reverse('native_ar_model', args=[asset.pk])) + '?' + urlencode({'token': token})
