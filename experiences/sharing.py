"""Teacher sharing tools and a deliberately public, read-only LMS preview."""
from html import escape
from django.http import JsonResponse

from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.http import require_GET

from .models import Experience
from .views import teacher_required


@never_cache
@teacher_required
@require_GET
def studio(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    share_url = request.build_absolute_uri(reverse('shared_experience', args=[pk]))
    embed_url = request.build_absolute_uri(reverse('embedded_experience', args=[pk]))
    embed_code = (
        f'<iframe src="{escape(embed_url, quote=True)}" '
        f'title="{escape(lesson.title, quote=True)} - XR Learning preview" '
        'width="100%" height="560" loading="lazy" '
        'style="border:0;border-radius:16px;" '
        'referrerpolicy="strict-origin-when-cross-origin"></iframe>'
    )
    button_code = (
        f'<a href="{escape(share_url, quote=True)}" target="_blank" '
        f'rel="noopener noreferrer">Explore {escape(lesson.title)} on XR Learning</a>'
    )
    instructions = (
        f'{lesson.title}\n\nOpen the interactive experience:\n{share_url}\n\n'
        'Sign in to XR Learning to explore the complete lesson. Rotate the model, '
        'select the learning points, and complete the knowledge check if included.\n\n'
        'For camera and AR activities, open in Safari on iPhone/iPad or Chrome on Android. '
        'If the link opens inside your LMS app, choose Open in browser.\n\n'
        'Return to your LMS to submit any work requested by your teacher.'
    )
    if request.GET.get('format') == 'json':
        if not lesson.is_published:
            return JsonResponse({'error': 'Publish this lesson before sharing it.'}, status=409)
        return JsonResponse({'title': lesson.title, 'url': share_url, 'embed': embed_code})
    return render(request, 'experiences/sharing.html', {
        'lesson': lesson, 'share_url': share_url, 'embed_url': embed_url,
        'embed_code': embed_code, 'button_code': button_code, 'instructions': instructions,
        'active_workspace': 'teacher', 'section': 'lessons',
    })


@never_cache
@xframe_options_exempt
@require_GET
def embedded_preview(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, is_published=True)
    response = render(request, 'student/embed_preview.html', {
        'lesson': lesson,
        'has_cover': lesson.assets.filter(kind='photo', active=True).exists(),
    })
    # Only this public teaser can be framed. Authenticated lessons retain DENY.
    response['Content-Security-Policy'] = (
        "default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors https: http:"
    )
    response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
