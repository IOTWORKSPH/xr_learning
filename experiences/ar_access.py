"""Expiring bearer URLs for native AR apps that cannot use browser cookies."""
from urllib.parse import urlencode

from django.core import signing
from django.urls import reverse

AR_TOKEN_SALT = 'xr-learning.native-ar-model.v1'
AR_TOKEN_MAX_AGE = 30 * 60


def native_model_url(request, lesson, asset, pose=(0, 0, 0)):
    token = signing.dumps({
        'asset': str(asset.pk), 'viewer': request.user.pk, 'pose': list(pose),
        'revision': lesson.updated_at.isoformat(), 'published': lesson.is_published,
    }, salt=AR_TOKEN_SALT, compress=True)
    return request.build_absolute_uri(reverse('native_ar_model', args=[asset.pk])) + '?' + urlencode({'token': token})


def rotation_quaternion(pose):
    """Euler X/Y/Z degrees, composed in XYZ order; glTF quaternion x/y/z/w."""
    import math
    x,y,z=[math.radians(v)/2 for v in pose]
    a,b,c=math.cos(x),math.cos(y),math.cos(z)
    d,e,f=math.sin(x),math.sin(y),math.sin(z)
    return [d*b*c+a*e*f,a*e*c-d*b*f,a*b*f+d*e*c,a*b*c-d*e*f]


def oriented_glb(data, pose):
    """Wrap scene roots, preserving original geometry, animation targets and BIN."""
    import json
    import struct
    if not any(pose):return data
    length,kind=struct.unpack_from('<II',data,12)
    document=json.loads(data[20:20+length])
    nodes=document.setdefault('nodes',[])
    for scene in document.get('scenes',[]):
        root=len(nodes)
        nodes.append({'name':'XR Learning orientation','rotation':rotation_quaternion(pose),'children':scene.get('nodes',[])})
        scene['nodes']=[root]
    payload=json.dumps(document,separators=(',',':')).encode()
    payload+=b' '*((-len(payload))%4)
    rest=data[20+length:]
    return struct.pack('<4sII',b'glTF',2,20+len(payload)+len(rest))+struct.pack('<II',len(payload),kind)+payload+rest
