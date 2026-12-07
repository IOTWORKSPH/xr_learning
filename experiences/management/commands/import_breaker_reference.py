"""Attach supplied reference files to one explicitly selected breaker draft."""
from pathlib import Path
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from experiences.asset_validation import photo_file, target_file, glb_file
from experiences.illustration import breaker_glb
from experiences.models import Experience, ExperienceAsset


PHOTO_NAMES = [
    ('d0359578-d522-4f48-b5a3-50e0fd5c5c85.jfif', 'Front view'),
    ('71367768-cb55-4669-9aed-95da08f29ea9.jfif', 'Side label'),
    ('a44b5838-7f6b-4776-b277-877c3cf9be31.jfif', 'Angled front view'),
    ('60f8d51e-01d7-46d6-8ca2-f5f9beacf4f7.jfif', 'Side view'),
    ('aeceeb93-57ac-4b13-bf91-8a940e8b73e7.jfif', 'Front detail'),
]


class Command(BaseCommand):
    help = 'Import the supplied breaker photos, an approximate exterior model, and optional compiled front-image target. Leaves the lesson private.'

    def add_arguments(self, parser):
        parser.add_argument('--lesson', required=True)
        parser.add_argument('--folder', required=True)
        parser.add_argument('--target')

    def handle(self, *args, **options):
        lesson = Experience.objects.filter(pk=options['lesson']).first()
        if not lesson or 'circuit breaker' not in lesson.title.lower() or lesson.educator.role not in {'teacher','both'}:
            raise CommandError('Select an existing circuit breaker lesson owned by a teacher.')
        folder = Path(options['folder'])
        # Validate every file before making database changes. No existing story is replaced.
        photos = [(label, photo_file(ContentFile((folder / name).read_bytes()))) for name, label in PHOTO_NAMES]
        model = glb_file(ContentFile(breaker_glb()))
        target = target_file(ContentFile(Path(options['target']).read_bytes())) if options.get('target') else None
        with transaction.atomic():
            attached=[]
            for label, data in photos:
                photo = lesson.assets.filter(kind='photo',label=label,active=True).first()
                if not photo:
                    photo = ExperienceAsset.objects.create(experience=lesson,kind='photo',label=label,file=data)
                attached.append(photo)
            if not lesson.assets.filter(kind='model',active=True).exists():
                ExperienceAsset.objects.create(experience=lesson,kind='model',file=model,illustrative=True,label='Approximate exterior illustration')
            if target and not lesson.assets.filter(kind='target',active=True).exists():
                ExperienceAsset.objects.create(experience=lesson,kind='target',file=target,source_photo=attached[0],label='Prepared front image')
            lesson.is_published=False
            lesson.published_at=None
            lesson.save(update_fields=['is_published','published_at','updated_at'])
        self.stdout.write(self.style.SUCCESS(f'Prepared private lesson {lesson.pk}. Review the illustrative model and test image tracking before publishing.'))
