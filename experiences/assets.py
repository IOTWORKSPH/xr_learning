from .models import ExperienceAsset


def asset_state(lesson):
    assets = list(lesson.assets.filter(active=True).select_related('source_photo'))
    photos = [asset for asset in assets if asset.kind == 'photo']
    model = next((asset for asset in reversed(assets) if asset.kind == 'model'), None)
    target = next((asset for asset in reversed(assets) if asset.kind == 'target' and asset.source_photo and asset.source_photo.active), None)
    errors = []
    if not lesson.explanation.strip():
        errors.append('Add a learning story in the lesson editor.')
    if not photos and not model:
        errors.append('Add a reference photo or a 3D model.')
    if lesson.trigger_type in {'image', 'both'} and (not model or not target):
        errors.append('For image AR, add a 3D model and prepare one photo for tracking.')
    if lesson.trigger_type == 'object':
        errors.append('Object recognition is not supported. Choose QR, image, or both.')
    return {'photos': photos, 'model_asset': model, 'target_asset': target, 'readiness_errors': errors}
