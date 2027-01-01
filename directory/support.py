from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import Case, Studio


class CaseForm(forms.ModelForm):
    class Meta:
        model = Case
        fields = ['kind','studio','subject','details']

    def __init__(self,user,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.user = user
        field = self.fields['studio']
        field.queryset = Studio.objects.filter(hidden=False,owner__is_active=True).order_by('name')
        field.label_from_instance = lambda s: f'{s.name} · #{s.pk}'

    def clean(self):
        data = super().clean()
        if data.get('kind') == 'Verification':
            studio = Studio.objects.filter(owner=self.user).first()
            if not studio or studio.hidden:
                raise forms.ValidationError('An active studio profile is required.')
            if data.get('studio') and data['studio'] != studio:
                raise forms.ValidationError('Only your own studio can be verified.')
            if studio.case_set.filter(kind='Verification',status__in=['Open','In review']).exists():
                raise forms.ValidationError('Your request is already in the queue.')
            data['studio'] = studio
        return data


@login_required
def cases(request):
    initial = {'kind':request.GET.get('kind','Support'),'studio':request.GET.get('studio')}
    form = CaseForm(request.user,request.POST if request.method=='POST' else None,initial=initial)
    if request.method=='POST' and form.is_valid():
        case = form.save(commit=False)
        case.requester = request.user
        case.submitted_name = case.studio.name if case.studio else ''
        case.save()
        return redirect('/support/#history')
    return render(request,'support.html',dict(title='Help centre',form=form,
        cases=Case.objects.filter(requester=request.user).order_by('-updated')))
