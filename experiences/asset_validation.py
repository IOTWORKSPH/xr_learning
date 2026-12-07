import io
import json
import struct
import warnings

import msgpack
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile


def photo_file(upload):
    if upload.size > 8 * 1024 * 1024:
        raise ValidationError('Choose a photo smaller than 8 MB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(upload) as image:
                if image.format not in {'JPEG', 'PNG', 'WEBP'} or image.width * image.height > 16000000:
                    raise ValidationError('Use a JPEG, PNG, or WebP photo up to 16 megapixels.')
                image.load()
                image = ImageOps.exif_transpose(image).convert('RGB')
                output = io.BytesIO()
                image.save(output, format='JPEG', quality=90)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombWarning, Image.DecompressionBombError) as error:
        raise ValidationError('This photo could not be read. Try a clear JPEG or PNG.') from error
    return ContentFile(output.getvalue(), name='reference.jpg')


def glb_file(upload):
    if upload.size > 20 * 1024 * 1024:
        raise ValidationError('Keep the GLB model below 20 MB for phone viewing.')
    data = upload.read()
    try:
        magic, version, length = struct.unpack_from('<4sII', data)
        if magic != b'glTF' or version != 2 or length != len(data):
            raise ValueError('header')
        size, kind = struct.unpack_from('<I4s', data, 12)
        if kind != b'JSON' or size > 2 * 1024 * 1024:
            raise ValueError('json')
        document = json.loads(data[20:20 + size].decode('utf-8'))
        if document.get('asset', {}).get('version') != '2.0' or not document.get('meshes'):
            raise ValueError('mesh')
        # A self-contained model cannot fetch private URLs, scripts, or remote textures.
        def check(value):
            if isinstance(value, dict):
                if 'uri' in value:
                    raise ValueError('external reference')
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
        check(document)
        offset = 20 + size
        binary_size, binary_kind = struct.unpack_from('<I4s', data, offset)
        if binary_kind != b'BIN\x00' or offset + 8 + binary_size != len(data):
            raise ValueError('binary')
        if len(document.get('buffers', [])) != 1 or document['buffers'][0]['byteLength'] > binary_size:
            raise ValueError('buffer')
        for view in document.get('bufferViews', []):
            if view.get('buffer', 0) != 0 or view.get('byteOffset', 0) < 0 or view['byteLength'] < 0 or view.get('byteOffset', 0) + view['byteLength'] > binary_size:
                raise ValueError('buffer view')
        if sum(a.get('count', 0) for a in document.get('accessors', []) if a.get('type') == 'VEC3') > 1000000:
            raise ValueError('complexity')
        if set(document.get('extensionsRequired', [])) - {'KHR_materials_unlit'}:
            raise ValueError('unsupported compression')
    except (ValueError, KeyError, TypeError, AttributeError, struct.error, UnicodeError, RecursionError) as error:
        raise ValidationError('Use a self-contained, uncompressed GLB 2.0 model with embedded materials. Export it again if needed.') from error
    return ContentFile(data, name='model.glb')


def target_file(upload):
    if upload.size > 5 * 1024 * 1024:
        raise ValidationError('Image tracking data must be smaller than 5 MB.')
    data = upload.read()
    try:
        value = msgpack.unpackb(data, raw=False, max_array_len=500000, max_map_len=100000)
        if not isinstance(value, dict) or value.get('v') != 2 or len(value.get('dataList', [])) != 1:
            raise ValueError('target count')
        item = value['dataList'][0]
        if not isinstance(item.get('targetImage'), dict) or not item.get('matchingData') or not item.get('trackingData'):
            raise ValueError('target data')
    except (ValueError, TypeError, KeyError, AttributeError, msgpack.ExtraData, msgpack.FormatError, msgpack.StackError) as error:
        raise ValidationError('Use the Prepare image button to build tracking data for one reference photo.') from error
    return ContentFile(data, name='target.mind')
