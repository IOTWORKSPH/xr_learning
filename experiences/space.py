"""Private object library, authorized lesson references, and expiring AR scenes."""
import base64
import io
import json
import struct
from functools import wraps

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .asset_validation import glb_file
from .models import ExperienceAsset, SpaceItem, SpaceScene

SALT = 'xr-learning.private-space.v1'
MAX_AGE = 1800


def member(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if request.user.role not in {'teacher', 'student', 'both'}:
            return redirect('onboarding')
        return view(request, *args, **kwargs)
    return guarded


def object_file(upload):
    if upload.name.lower().endswith('.glb'):
        return glb_file(upload)
    if not upload.name.lower().endswith('.gltf') or upload.size > 20 * 1024 * 1024:
        raise ValidationError('Choose a GLB or a self-contained glTF file below 20 MB.')
    try:
        doc = json.loads(upload.read())
        buffers = doc['buffers']
        if len(buffers) != 1:
            raise ValueError()
        uri = buffers[0].pop('uri')
        if not uri.startswith(('data:application/octet-stream;base64,', 'data:application/gltf-buffer;base64,')):
            raise ValueError()
        binary = bytearray(base64.b64decode(uri.split(',', 1)[1], validate=True))
        if len(binary) != buffers[0]['byteLength']:
            raise ValueError()
        for image in doc.get('images', []):
            if 'uri' not in image:
                continue
            header, encoded = image.pop('uri').split(',', 1)
            if header not in {'data:image/png;base64', 'data:image/jpeg;base64', 'data:image/webp;base64'}:
                raise ValueError()
            data = base64.b64decode(encoded, validate=True)
            binary.extend(b'\x00' * (-len(binary) % 4))
            views = doc.setdefault('bufferViews', [])
            image['bufferView'] = len(views)
            image['mimeType'] = header[5:].split(';')[0]
            views.append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data)})
            binary.extend(data)
        buffers[0]['byteLength'] = len(binary)
        binary.extend(b'\x00' * (-len(binary) % 4))
        raw = json.dumps(doc, separators=(',', ':')).encode()
        raw += b' ' * (-len(raw) % 4)
        data = struct.pack('<4sII', b'glTF', 2, 28 + len(raw) + len(binary))
        data += struct.pack('<II', len(raw), 0x4E4F534A) + raw
        data += struct.pack('<II', len(binary), 0x004E4942) + binary
        return glb_file(ContentFile(data, name='model.glb'))
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, RecursionError) as error:
        raise ValidationError('Use a self-contained glTF with embedded buffers and images, or export as GLB. External files and URLs are not supported.') from error


class UploadForm(forms.Form):
    title = forms.CharField(max_length=150, label='Object name', widget=forms.TextInput(attrs={'placeholder': 'e.g. My outlet model'}))
    model = forms.FileField(label='3D file', widget=forms.ClearableFileInput(attrs={'accept': '.glb,.gltf'}))

    def clean_model(self):
        return object_file(self.cleaned_data['model'])


def lesson_models(user):
    return ExperienceAsset.objects.filter(kind='model', active=True).filter(
        Q(experience__is_published=True) | Q(experience__educator=user)
    ).select_related('experience')


@never_cache
@member
@require_http_methods(['GET', 'POST'])
def workspace(request):
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        if request.user.space_items.count() >= 50:
            form.add_error(None, 'Your library holds 50 private objects. Remove an unused object before adding another.')
        else:
            SpaceItem.objects.create(owner=request.user, title=form.cleaned_data['title'], file=form.cleaned_data['model'])
            messages.success(request, 'Your private object is ready. Select it from My uploads to add it to your space.')
            return redirect('place_in_space')
    library = [{'id': str(item.pk), 'kind': 'private', 'title': item.title,
                'category': 'uploads', 'url': reverse('space_item_file', args=[item.pk])} for item in request.user.space_items.all()]
    for item in lesson_models(request.user).order_by('-experience__updated_at')[:100]:
        library.append({'id': str(item.pk), 'kind': 'lesson', 'title': item.experience.title,
                        'category': 'published' if item.experience.is_published else 'my-lessons',
                        'url': reverse('experience_asset_file', args=[item.pk])})
    role = request.session.get('active_workspace')
    if role not in {'teacher', 'student'} or request.user.role != 'both':
        role = 'student' if request.user.role == 'student' else 'teacher'
    return render(request, 'space/workspace.html', {'form': form, 'library': library,
        'active_workspace': role, 'section': 'space', 'uploads': request.user.space_items.all()})


@never_cache
@member
@require_GET
def item_file(request, pk):
    item = get_object_or_404(SpaceItem, pk=pk, owner=request.user)
    response = FileResponse(item.file.open('rb'), content_type='model/gltf-binary')
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@member
@require_POST
def remove_item(request, pk):
    item = get_object_or_404(SpaceItem, pk=pk, owner=request.user)
    file = item.file
    item.delete()
    file.delete(save=False)
    messages.success(request, 'Private object removed.')
    return redirect('place_in_space')


def resolve_sources(user, sources):
    if not isinstance(sources, list) or not 1 <= len(sources) <= 6:
        raise Http404('Choose one to six accessible objects.')
    for source in sources:
        if not isinstance(source, dict):
            raise Http404()
        try:
            if source.get('kind') == 'private':
                get_object_or_404(SpaceItem, pk=source.get('id'), owner=user)
            elif source.get('kind') == 'lesson':
                get_object_or_404(lesson_models(user), pk=source.get('id'))
            else:
                raise Http404()
        except (ValidationError, ValueError, TypeError) as error:
            raise Http404() from error


@never_cache
@member
@require_POST
def prepare_scene(request):
    try:
        sources = json.loads(request.POST.get('sources', ''))
        resolve_sources(request.user, sources)
        upload = request.FILES.get('model')
        if not upload:
            raise ValidationError('Prepare your arrangement first.')
        model = glb_file(upload)
    except (ValueError, ValidationError) as error:
        return JsonResponse({'error': str(error)}, status=400)
    scene = SpaceScene.objects.create(owner=request.user, file=model, sources=sources)
    # Bound temporary storage per account. These are AR exports, not saved room scans.
    for old in SpaceScene.objects.filter(owner=request.user).order_by('-created_at')[10:]:
        file = old.file
        old.delete()
        file.delete(save=False)
    token = signing.dumps({'scene': str(scene.pk), 'owner': request.user.pk}, salt=SALT)
    from urllib.parse import urlencode
    url = request.build_absolute_uri(reverse('space_scene_file', args=[scene.pk])) + '?' + urlencode({'token': token})
    return JsonResponse({'url': url, 'max_age': MAX_AGE})


@never_cache
@require_GET
def scene_file(request, pk):
    try:
        grant = signing.loads(request.GET.get('token', ''), salt=SALT, max_age=MAX_AGE)
        if not isinstance(grant, dict) or grant.get('scene') != str(pk):
            raise Http404()
    except signing.BadSignature as error:
        raise Http404('Reopen Place in Space to renew your scene.') from error
    scene = get_object_or_404(SpaceScene, pk=pk, owner_id=grant.get('owner'))
    user = get_user_model().objects.filter(pk=scene.owner_id, is_active=True, role__in=['teacher', 'student', 'both']).first()
    if not user:
        raise Http404()
    resolve_sources(user, scene.sources)
    response = FileResponse(scene.file.open('rb'), content_type='model/gltf-binary')
    response['Access-Control-Allow-Origin'] = '*'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Referrer-Policy'] = 'no-referrer'
    return response
