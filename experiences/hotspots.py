import math
from urllib.parse import urlsplit
from uuid import UUID

from django import forms
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404
from django.views.decorators.cache import never_cache

from .models import Experience, ExperienceAsset, ModelHotspot
from .views import teacher_required


class HotspotForm(forms.Form):
    model_id = forms.UUIDField(widget=forms.HiddenInput)
    hotspot_id = forms.UUIDField(required=False, widget=forms.HiddenInput)
    position = forms.JSONField(widget=forms.HiddenInput)
    normal = forms.JSONField(widget=forms.HiddenInput)
    label = forms.CharField(max_length=80, label='Name this part', widget=forms.TextInput(attrs={'placeholder':'e.g. Operating handle'}))
    explanation = forms.CharField(max_length=1500, label='What should learners notice?', widget=forms.Textarea(attrs={'rows':5,'placeholder':'Explain this part in a few clear sentences.'}))
    resource_url = forms.URLField(max_length=1000, required=False, label='Optional video or website', widget=forms.URLInput(attrs={'placeholder':'https://...'}))
    resource_label = forms.CharField(max_length=80, required=False, label='Link button text', widget=forms.TextInput(attrs={'placeholder':'e.g. Watch the explanation'}))

    def vector(self, name):
        value = self.cleaned_data[name]
        if not isinstance(value, list) or len(value) != 3 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10000 for v in value):
            raise forms.ValidationError('Tap a point on the model to place this hotspot.')
        return value

    def clean_position(self):
        return self.vector('position')

    def clean_normal(self):
        value=self.vector('normal')
        length=math.sqrt(sum(v*v for v in value))
        if length<0.00001:
            raise forms.ValidationError('Choose a valid surface on the model.')
        return [v/length for v in value]

    def clean_resource_url(self):
        value=self.cleaned_data['resource_url']
        if value:
            url=urlsplit(value)
            if url.scheme!='https' or url.username or url.password:
                raise forms.ValidationError('Use an HTTPS video or website link without a username or password.')
        return value


def hotspot_data(model):
    if not model:
        return []
    return [{'id':str(point.pk),'label':point.label,'explanation':point.explanation,
        'position':point.position,'normal':point.normal,'resource_url':point.resource_url,
        'resource_label':point.resource_label or 'Open learning resource'} for point in model.hotspots.all()]


@never_cache
@teacher_required
def editor(request, pk):
    lesson=get_object_or_404(Experience,pk=pk,educator=request.user)
    model=lesson.assets.filter(kind='model',active=True).last()
    if not model:
        messages.info(request,'Add a 3D model first, then place your learning hotspots.')
        return redirect('experience_assets',pk=pk)
    form=HotspotForm(request.POST if request.method=='POST' else None,initial={'model_id':model.pk})
    if request.method=='POST':
        with transaction.atomic():
            lesson=Experience.objects.select_for_update().get(pk=pk)
            if request.POST.get('model_id')!=str(model.pk) or not ExperienceAsset.objects.filter(pk=model.pk,active=True).exists():
                form.add_error(None,'The model changed. Reopen the hotspot editor before saving.')
            elif request.POST.get('action') in {'remove','up','down'}:
                try:
                    point_id=UUID(request.POST.get('hotspot_id',''))
                except (ValueError,TypeError,AttributeError) as error:
                    raise Http404('Hotspot unavailable.') from error
                point=get_object_or_404(ModelHotspot,pk=point_id,model=model)
                if request.POST['action']=='remove':
                    point.delete()
                else:
                    points=list(model.hotspots.all())
                    index=next(i for i,p in enumerate(points) if p.pk==point.pk)
                    other=index+(-1 if request.POST['action']=='up' else 1)
                    if 0<=other<len(points):
                        points[index],points[other]=points[other],points[index]
                        for i,p in enumerate(points): p.order=i+1
                        ModelHotspot.objects.bulk_update(points,['order'])
                lesson.is_published=False
                lesson.published_at=None
                lesson.save(update_fields=['is_published','published_at','updated_at'])
                messages.success(request,'Hotspots updated. Review your lesson before publishing again.')
                return redirect('experience_hotspots',pk=pk)
            elif form.is_valid():
                data=form.cleaned_data
                point=get_object_or_404(ModelHotspot,pk=data['hotspot_id'],model=model) if data['hotspot_id'] else None
                if point is None and model.hotspots.count()>=20:
                    form.add_error(None,'Keep up to 20 hotspots per model. Edit or remove an existing point first.')
                else:
                    point=point or ModelHotspot(model=model,order=model.hotspots.count()+1)
                    for name in ['position','normal','label','explanation','resource_url','resource_label']:
                        setattr(point,name,data[name])
                    point.save()
                    lesson.is_published=False
                    lesson.published_at=None
                    lesson.save(update_fields=['is_published','published_at','updated_at'])
                    messages.success(request,'Hotspot saved. Add another point, or preview your lesson before publishing.')
                    return redirect('experience_hotspots',pk=pk)
    return render(request,'experiences/hotspots.html',{'lesson':lesson,'model_asset':model,'form':form,
        'hotspots':hotspot_data(model),'active_workspace':'teacher','section':'lessons'})
