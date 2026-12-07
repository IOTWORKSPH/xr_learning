import uuid

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Experience, KnowledgeCheck, CheckQuestion, KnowledgeAttempt
from .views import teacher_required


class QuestionForm(forms.Form):
    question_id = forms.UUIDField(required=False, widget=forms.HiddenInput)
    prompt = forms.CharField(max_length=300, label='What would you like to ask?', widget=forms.Textarea(attrs={'rows':3,'placeholder':'Ask one clear question about the lesson.'}))
    option_a = forms.CharField(max_length=200, label='Answer A')
    option_b = forms.CharField(max_length=200, label='Answer B')
    option_c = forms.CharField(max_length=200, required=False, label='Answer C')
    option_d = forms.CharField(max_length=200, required=False, label='Answer D')
    correct_choice = forms.ChoiceField(choices=[(str(i),letter) for i,letter in enumerate('ABCD')],widget=forms.RadioSelect,label='Which answer is correct?')
    explanation = forms.CharField(max_length=1000, required=False, label='Explain the answer',widget=forms.Textarea(attrs={'rows':3,'placeholder':'Help learners understand why this answer fits.'}))
    hint = forms.CharField(max_length=300, required=False, label='A helpful hint',widget=forms.Textarea(attrs={'rows':2,'placeholder':'A small clue, without giving away the answer.'}))

    def clean(self):
        data=super().clean()
        options=[data.get('option_'+letter,'') for letter in 'abcd']
        if options[3] and not options[2]:
            self.add_error('option_c','Add answer C before using answer D.')
        choices=[value for value in options if value]
        if len({value.casefold() for value in choices})!=len(choices):
            self.add_error(None,'Make each answer choice different.')
        if data.get('correct_choice') is not None:
            index=int(data['correct_choice'])
            if not options[index]:
                self.add_error('correct_choice','Choose a correct answer that has answer text.')
        data['choices']=choices
        return data


def question_data(check):
    # Only rendered inside the owning teacher's editor, never the learner form.
    return [{'id':str(q.pk),'prompt':q.prompt,'choices':q.choices,'correct_choice':q.correct_choice,
        'explanation':q.explanation,'hint':q.hint} for q in check.questions.all()] if check else []


def invalidate(lesson, check):
    check.revision=uuid.uuid4()
    check.save()
    lesson.is_published=False
    lesson.published_at=None
    lesson.save(update_fields=['is_published','published_at','updated_at'])


@never_cache
@teacher_required
@require_http_methods(["GET", "POST"])
def editor(request, pk):
    lesson=get_object_or_404(Experience,pk=pk,educator=request.user)
    check=KnowledgeCheck.objects.filter(experience=lesson).first()
    form=QuestionForm(request.POST if request.method=='POST' else None)
    if request.method=='POST':
        with transaction.atomic():
            lesson=Experience.objects.select_for_update().get(pk=pk,educator=request.user)
            check,_=KnowledgeCheck.objects.get_or_create(experience=lesson)
            action=request.POST.get('action','save')
            if action=='settings':
                enabled=request.POST.get('enabled')=='yes'
                if enabled and not check.questions.exists():
                    messages.error(request,'Add at least one question before including the check.')
                else:
                    check.enabled=enabled
                    invalidate(lesson,check)
                    messages.success(request,'Knowledge check settings saved. Review and publish your lesson when ready.')
                return redirect('knowledge_editor',pk=pk)
            if action in {'remove','up','down'}:
                try: question_id=uuid.UUID(request.POST.get('question_id',''))
                except (ValueError,TypeError,AttributeError) as error: raise Http404('Question not available.') from error
                question=get_object_or_404(CheckQuestion,pk=question_id,assessment=check)
                if action=='remove':
                    question.delete()
                    if not check.questions.exists():check.enabled=False
                else:
                    questions=list(check.questions.all())
                    index=next(i for i,q in enumerate(questions) if q.pk==question.pk)
                    target=index+(-1 if action=='up' else 1)
                    if 0<=target<len(questions):
                        questions[index],questions[target]=questions[target],questions[index]
                        for i,q in enumerate(questions):q.order=i+1
                        CheckQuestion.objects.bulk_update(questions,['order'])
                invalidate(lesson,check)
                messages.success(request,'Questions updated. Review your check before publishing again.')
                return redirect('knowledge_editor',pk=pk)
            if form.is_valid():
                data=form.cleaned_data
                question=get_object_or_404(CheckQuestion,pk=data['question_id'],assessment=check) if data['question_id'] else None
                count=check.questions.count()
                if question is None and count>=10:
                    form.add_error(None,'Keep this quick check to ten questions. Edit or remove an existing question first.')
                else:
                    question=question or CheckQuestion(assessment=check,order=count+1)
                    for name in ['prompt','explanation','hint','choices']:setattr(question,name,data[name])
                    question.correct_choice=int(data['correct_choice'])
                    question.save()
                    if count==0:check.enabled=True
                    invalidate(lesson,check)
                    messages.success(request,'Question saved. Preview your check, then review and publish your lesson when ready.')
                    return redirect('knowledge_editor',pk=pk)
    return render(request,'experiences/knowledge_editor.html',{'lesson':lesson,'check':check,'questions':question_data(check),
        'form':form,'active_workspace':'teacher','section':'lessons'})


class AnswerForm(forms.Form):
    revision=forms.UUIDField(widget=forms.HiddenInput)

    def __init__(self,*args,check,questions,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['revision'].initial=check.revision
        self.rows=[]
        for index,question in enumerate(questions):
            name='question_'+str(question.pk)
            self.fields[name]=forms.ChoiceField(label=question.prompt,choices=[(str(i),text) for i,text in enumerate(question.choices)],widget=forms.RadioSelect)
            self.rows.append({'number':index+1,'field':self[name],'hint':question.hint})


def lesson_check_context(lesson, user):
    check=KnowledgeCheck.objects.filter(experience=lesson,enabled=True).annotate(question_count=Count('questions')).filter(question_count__gt=0).first()
    if not check:return None
    best=KnowledgeAttempt.objects.filter(assessment=check,learner=user,revision=check.revision).aggregate(value=Max('score'))['value']
    return {'check':check,'count':check.question_count,'best':best}


@never_cache
@login_required
@require_http_methods(["GET", "POST"])
def learner(request, pk):
    from .media_views import readable_lesson
    if not request.user.role:
        request.session['pending_check_lesson']=str(pk)
        return redirect('onboarding')
    lesson=readable_lesson(request,pk)
    owner=lesson.educator_id==request.user.pk
    check=get_object_or_404(KnowledgeCheck,experience=lesson)
    if not check.enabled and not owner:raise Http404('This check is not available.')
    questions=list(check.questions.all())
    if not questions:raise Http404('No questions have been added.')
    result=None
    status=200
    notice=''
    form=AnswerForm(request.POST if request.method=='POST' else None,check=check,questions=questions)
    if request.method=='POST' and request.POST.get('revision')!=str(check.revision):
        form=AnswerForm(check=check,questions=questions)
        notice='Your teacher updated this check. Review the refreshed questions and submit again.'
        status=409
    elif request.method=='POST' and form.is_valid():
        with transaction.atomic():
            locked=Experience.objects.select_for_update().get(pk=lesson.pk)
            current=KnowledgeCheck.objects.get(pk=check.pk)
            if not owner and (not locked.is_published or not current.enabled):raise Http404('This check is no longer available.')
            if form.cleaned_data['revision']!=current.revision or current.revision!=check.revision:
                check=current
                questions=list(check.questions.all())
                form=AnswerForm(check=check,questions=questions)
                notice='Your teacher updated this check. Review the refreshed questions and submit again.'
                status=409
            else:
                answers=[]
                for question in questions:
                    selected=int(form.cleaned_data['question_'+str(question.pk)])
                    answers.append({'prompt':question.prompt,'selected':question.choices[selected],
                        'correct_answer':question.choices[question.correct_choice],'correct':selected==question.correct_choice,'explanation':question.explanation})
                score=sum(answer['correct'] for answer in answers)
                if owner:
                    result={'score':score,'total':len(questions),'answers':answers,'preview':True}
                else:
                    attempt=KnowledgeAttempt.objects.create(assessment=check,learner=request.user,revision=check.revision,score=score,total=len(questions),answers=answers)
                    return redirect(request.path+'?attempt='+str(attempt.pk))
    if request.method=='GET' and request.GET.get('attempt'):
        try: attempt_id=uuid.UUID(request.GET['attempt'])
        except (ValueError,TypeError) as error:raise Http404('Result unavailable.') from error
        attempt=get_object_or_404(KnowledgeAttempt,pk=attempt_id,assessment=check,learner=request.user,revision=check.revision)
        result={'score':attempt.score,'total':attempt.total,'answers':attempt.answers,'preview':False}
    if result:result['percentage']=round(result['score']/result['total']*100)
    return render(request,'student/knowledge_check.html',{'lesson':lesson,'check':check,'form':form,'rows':form.rows,
        'question_count':len(questions),'result':result,'owner_preview':owner,'notice':notice},status=status)
