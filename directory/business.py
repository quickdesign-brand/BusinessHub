from decimal import Decimal

from django import forms
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone

from .models import Enquiry, Quotation, QuoteLine, Studio


class Date(forms.DateInput):
    input_type = 'date'


class Lead(forms.ModelForm):
    progress = forms.IntegerField(min_value=0, max_value=100, label='Project progress (%)')

    class Meta:
        model = Enquiry
        fields = ['stage','follow_up','notes','progress','milestone','deadline']
        widgets = {'follow_up':Date(), 'deadline':Date()}
        labels = {'notes':'Private notes','milestone':'Current milestone','deadline':'Target completion'}

    def clean(self):
        data = super().clean()
        if data.get('stage') == 'Completed':
            data['progress'] = 100
        return data


class Offer(forms.ModelForm):
    class Meta:
        model = Quotation
        fields = ['valid_until','terms']
        widgets = {'valid_until':Date()}

    def clean_valid_until(self):
        value = self.cleaned_data['valid_until']
        if value < timezone.localdate():
            raise forms.ValidationError('Choose today or later.')
        return value


class Line(forms.Form):
    description = forms.CharField(max_length=120)
    quantity = forms.IntegerField(min_value=1,max_value=99999)
    rate = forms.DecimalField(min_value=Decimal('0.01'),decimal_places=2,max_digits=10,label='Unit rate (₹)')


Lines = forms.formset_factory(Line, extra=2, min_num=1, validate_min=True,
                             max_num=20, validate_max=True)


@login_required
def dashboard(request):
    from .operations import insights
    studio = get_object_or_404(Studio,owner=request.user)
    items = Enquiry.objects.filter(studio=studio).select_related('customer')
    today = timezone.localdate()
    due = items.filter(follow_up__lte=today)
    active = items.filter(stage='In progress').count()
    total = items.count()
    won = active + items.filter(stage='Completed').count()
    value = Quotation.objects.filter(enquiry__studio=studio,status='Accepted').aggregate(v=Sum('total'))['v']
    stage = request.GET.get('stage','')
    rows = due if stage == 'due' else items.filter(stage=stage) if stage else items
    query = request.GET.get('q','').strip()
    if query:
        rows = rows.filter(Q(customer__username__icontains=query)|Q(message__icontains=query))
    return render(request,'dashboard.html',dict(title='Business dashboard',stats=insights(studio),studio=studio,
        today=today, due=due.count(), active=active, total=total, value=value or 0,
        conversion=round(100*won/total) if total else 0, stages=Enquiry.stages, stage=stage,
        query=query, rows=rows.order_by('-created')))


@login_required
def lead(request,pk):
    item = get_object_or_404(Enquiry,pk=pk,studio__owner=request.user)
    post = request.POST if request.method=='POST' else None
    editing = post is not None and post.get('action')=='edit'
    form = Lead(post if editing else None,instance=item)
    offer = Offer(None if editing else post)
    lines = Lines(None if editing else post)
    if editing:
        if form.is_valid():
            form.save()
            return redirect('lead',pk)
    elif post is not None and offer.is_valid() and lines.is_valid():
        entries = [QuoteLine(**data) for data in lines.cleaned_data if data]
        try:
            with transaction.atomic():
                item.quotation_set.filter(status='Pending').update(status='Replaced')
                quote = offer.save(commit=False)
                quote.enquiry = item
                quote.total = sum(row.amount for row in entries)
                quote.save()
                for row in entries:
                    row.quotation = quote
                QuoteLine.objects.bulk_create(entries)
                Enquiry.objects.filter(pk=pk,stage__in=['New','Contacted']).update(stage='Quoted')
            return redirect('quote',quote.pk)
        except IntegrityError:
            offer.add_error(None,'An accepted quotation is already on file.')
    return render(request,'lead.html',dict(title='Manage lead',item=item,form=form,
        offer=offer,lines=lines,accepted=item.quotation_set.filter(status='Accepted').exists()))


@login_required
def quote(request,pk):
    q = get_object_or_404(Quotation.objects.filter(Q(enquiry__customer=request.user) |
        Q(enquiry__studio__owner=request.user)),pk=pk)
    customer = q.enquiry.customer_id == request.user.pk
    expired = q.valid_until < timezone.localdate() and q.status == 'Pending'
    if request.method == 'POST':
        decision = request.POST.get('decision')
        if not customer or expired or decision not in ('Accepted','Declined'):
            return HttpResponseForbidden()
        with transaction.atomic():
            if not Quotation.objects.filter(pk=pk,status='Pending').update(status=decision):
                return HttpResponseForbidden()
            if decision == 'Accepted':
                Enquiry.objects.filter(pk=q.enquiry_id).exclude(stage='Completed').update(stage='In progress')
        return redirect('quote',pk)
    return render(request,'quote.html',dict(title='Quotation',q=q,expired=expired,customer=customer))
