import io

import qrcode
from django.contrib.auth import get_user_model
from django.core import signing
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from PIL import Image, ImageOps

from .asset_forms import AssetForm
from .assets import asset_state
from .models import Experience, ExperienceAsset
from .views import teacher_required
from .ar_access import AR_TOKEN_SALT, AR_TOKEN_MAX_AGE, native_model_url
from .hotspots import hotspot_data
from .knowledge import lesson_check_context


def readable_lesson(request, pk):
    lesson = get_object_or_404(Experience, pk=pk)
    owner = lesson.educator_id == request.user.pk and request.user.role in {'teacher', 'both'}
    learner = lesson.is_published and request.user.role in {'student', 'teacher', 'both'}
    if not owner and not learner:
        raise Http404('Lesson not available.')
    return lesson


@teacher_required
def studio(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    form = AssetForm(request.POST if request.method == 'POST' else None, request.FILES if request.method == 'POST' else None)
    state = asset_state(lesson)
    if request.method == 'POST' and form.is_valid():
        source = None
        if form.cleaned_data['target']:
            source = lesson.assets.filter(pk=form.cleaned_data['source_photo'], active=True, kind='photo').first()
            if source is None:
                form.add_error(None, 'Choose one of this lesson’s active reference photos.')
        if len(state['photos']) + len(form.cleaned_data['photos']) > 10:
            form.add_error('photos', 'Keep up to ten reference photos. Remove an unused photo first.')
        if not form.errors:
            with transaction.atomic():
                for photo in form.cleaned_data['photos']:
                    ExperienceAsset.objects.create(experience=lesson, kind='photo', file=photo, label='Reference photo')
                for kind in ['model', 'target']:
                    upload = form.cleaned_data[kind]
                    if upload:
                        lesson.assets.filter(kind=kind, active=True).update(active=False)
                        ExperienceAsset.objects.create(experience=lesson, kind=kind, file=upload,
                            label='Illustrative exterior model' if kind == 'model' and form.cleaned_data['illustrative'] else 'Learning model' if kind == 'model' else 'Prepared image target',
                            illustrative=kind == 'model' and form.cleaned_data['illustrative'], source_photo=source if kind == 'target' else None)
                lesson.is_published = False
                lesson.published_at = None
                lesson.save(update_fields=['is_published', 'published_at', 'updated_at'])
            if request.headers.get('X-Requested-With') == 'fetch':
                return JsonResponse({'ok': True})
            messages.success(request, 'Your learning materials are saved. Review before publishing.')
            return redirect('experience_assets', pk=lesson.pk)
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'fetch':
        return JsonResponse({'errors': form.errors.get_json_data()}, status=400)
    return render(request, 'experiences/assets.html', dict(state, lesson=lesson, form=form,
        active_workspace='teacher', section='lessons', learner_url=request.build_absolute_uri(reverse('shared_experience', args=[lesson.pk]))))


@teacher_required
@require_POST
def publish(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    if request.POST.get('action') == 'unpublish':
        lesson.is_published = False
        lesson.published_at = None
        lesson.save(update_fields=['is_published', 'published_at', 'updated_at'])
        messages.success(request, 'This experience is private again. Learner links are disabled.')
    else:
        state = asset_state(lesson)
        errors = list(state['readiness_errors'])
        if request.POST.get('reviewed') != 'yes':
            errors.append('Confirm that you reviewed the photos, model, and learning content.')
        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            lesson.is_published = True
            lesson.published_at = timezone.now()
            lesson.save(update_fields=['is_published', 'published_at', 'updated_at'])
            messages.success(request, 'Published! Your share link and QR code are ready. Visitors can preview, then sign in for the full lesson.')
            return redirect(reverse('experience_assets', args=[pk]) + '#share-lesson')
    return redirect('experience_assets', pk=pk)


@teacher_required
@require_POST
def remove_asset(request, pk, asset_id):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    asset = get_object_or_404(ExperienceAsset, pk=asset_id, experience=lesson, active=True)
    asset.active = False
    asset.save(update_fields=['active'])
    lesson.assets.filter(source_photo=asset, active=True).update(active=False)
    lesson.is_published = False
    lesson.published_at = None
    lesson.save(update_fields=['is_published', 'published_at', 'updated_at'])
    messages.success(request, 'Material removed from this lesson. Review it before publishing again.')
    return redirect('experience_assets', pk=pk)


@login_required
def asset_file(request, asset_id):
    asset = get_object_or_404(ExperienceAsset.objects.select_related('experience'), pk=asset_id, active=True)
    readable_lesson(request, asset.experience_id)
    if asset.kind == 'target' and (not asset.source_photo or not asset.source_photo.active):
        raise Http404('Target is no longer available.')
    types = {'photo': 'image/jpeg', 'model': 'model/gltf-binary', 'target': 'application/octet-stream'}
    response = FileResponse(asset.file.open('rb'), content_type=types[asset.kind], as_attachment=request.GET.get('download') == '1', filename={'photo':'reference.jpg','model':'learning-model.glb','target':'target.mind'}[asset.kind])
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@teacher_required
def qr_code(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    output = io.BytesIO()
    qrcode.make(request.build_absolute_uri(reverse('shared_experience', args=[pk]))).save(output, format='PNG')
    output.seek(0)
    response = FileResponse(output, content_type='image/png', as_attachment=request.GET.get('download') == '1', filename='xr-learning-qr.png')
    response['Cache-Control'] = 'private, no-store'
    return response


@never_cache
def shared_preview(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, is_published=True)
    return render(request, 'student/shared_preview.html', {
        'lesson': lesson,
        'has_cover': lesson.assets.filter(kind='photo', active=True).exists(),
        'full_lesson_url': reverse('learner_experience', args=[pk]),
    })


@never_cache
def shared_cover(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, is_published=True)
    photo = lesson.assets.filter(kind='photo', active=True).first()
    if not photo:
        raise Http404('No preview image.')
    output = io.BytesIO()
    with photo.file.open('rb') as source, Image.open(source) as image:
        # Only a small preview is public. Original photos, GLB and targets still
        # use authenticated asset routes, even for published lessons.
        image = ImageOps.exif_transpose(image).convert('RGB')
        image.thumbnail((640, 480))
        image.save(output, format='JPEG', quality=80)
    output.seek(0)
    response = FileResponse(output, content_type='image/jpeg')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@never_cache
def native_ar_model(request, asset_id):
    # A Scene Viewer request comes from Android's native app, without cookies.
    # This capability is issued only in an authorized full lesson, never in a
    # public preview. Recheck publication, revision, asset and viewer on fetch.
    try:
        grant = signing.loads(request.GET.get('token', ''), salt=AR_TOKEN_SALT, max_age=AR_TOKEN_MAX_AGE)
        if not isinstance(grant, dict) or grant.get('asset') != str(asset_id) or not isinstance(grant.get('viewer'), int):
            raise Http404('AR link unavailable.')
    except signing.BadSignature as error:
        raise Http404('AR link expired. Reopen the lesson.') from error
    asset = get_object_or_404(ExperienceAsset.objects.select_related('experience'), pk=asset_id, kind='model', active=True)
    lesson = asset.experience
    if grant.get('revision') != lesson.updated_at.isoformat() or grant.get('published') != lesson.is_published:
        raise Http404('AR link changed. Reopen the lesson.')
    viewer = get_user_model().objects.filter(pk=grant.get('viewer'), is_active=True).first()
    if not viewer or viewer.role not in {'teacher', 'student', 'both'}:
        raise Http404('AR link unavailable.')
    if not lesson.is_published and not (viewer.pk == lesson.educator_id and viewer.role in {'teacher', 'both'}):
        raise Http404('AR link unavailable.')
    from .ar_access import oriented_glb
    pose=grant.get('pose',[0,0,0])
    if not isinstance(pose,list) or len(pose)!=3 or any(type(v) is not int or not -180<=v<=180 for v in pose):
        raise Http404('Invalid orientation.')
    if any(pose):
        with asset.file.open('rb') as source:
            stream=io.BytesIO(oriented_glb(source.read(),pose))
    else:
        stream=asset.file.open('rb')
    response = FileResponse(stream, content_type='model/gltf-binary', filename='learning-model.glb')
    response['X-Content-Type-Options'] = 'nosniff'
    response['Referrer-Policy'] = 'no-referrer'
    # The URL itself carries the expiring grant; no cookie credentials are used.
    response['Access-Control-Allow-Origin'] = '*'
    return response


@never_cache
@login_required
def refresh_ar_source(request, pk):
    lesson = readable_lesson(request, pk)
    model = lesson.assets.filter(kind='model', active=True).last()
    if not model:
        raise Http404('No AR model available.')
    from .ar_access import rotation_quaternion
    try:
        pose=tuple(int(request.GET.get(axis,'0')) for axis in ('tilt','turn','roll'))
        if any(not -180<=v<=180 for v in pose):raise ValueError()
    except ValueError:
        return JsonResponse({'error':'Use whole angles from -180 to 180.'},status=400)
    return JsonResponse({'url': native_model_url(request, lesson, model, pose), 'max_age': AR_TOKEN_MAX_AGE, 'quaternion':rotation_quaternion(pose)})


@never_cache
def learner(request, pk, scan=False):
    if not request.user.is_authenticated:
        get_object_or_404(Experience, pk=pk, is_published=True)
        if scan:
            return redirect_to_login(request.get_full_path())
        return redirect('shared_experience', pk=pk)
    if not request.user.role:
        request.session['pending_lesson'] = str(pk)
        return redirect('onboarding')
    lesson = readable_lesson(request, pk)
    state = asset_state(lesson)
    if scan and (not state['model_asset'] or not state['target_asset']):
        raise Http404('Image AR is not ready for this lesson.')
    return render(request, 'student/image_ar.html' if scan else 'student/experience.html', dict(state, lesson=lesson,
        knowledge=lesson_check_context(lesson,request.user) if not scan else None,
        hotspots=hotspot_data(state['model_asset']),
        ar_model_url=native_model_url(request, lesson, state['model_asset']) if state['model_asset'] and not scan else None,
        ar_token_max_age=AR_TOKEN_MAX_AGE,
        owner_preview=lesson.educator_id == request.user.pk))
