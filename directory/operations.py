from decimal import Decimal

from django import forms
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .business import Date
from .models import Enquiry, Invoice, Membership, Quotation, Receipt, Studio, WorkItem


class TeamForm(forms.Form):
    username = forms.CharField(max_length=150)
    role = forms.ChoiceField(choices=Membership._meta.get_field('role').choices)


class TaskForm(forms.ModelForm):
    class Meta:
        model = WorkItem
        fields = ['project','milestone','task','due','assignee']
        widgets = {'due': Date()}

    def __init__(self, studio, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['project'].queryset = studio.enquiry_set.select_related('customer')
        self.fields['project'].label_from_instance = lambda e: f'#{e.pk} · {e.customer.username}'
        self.fields['assignee'].queryset = studio.membership_set.select_related('user')


@login_required
def work(request):
    owner = Studio.objects.filter(owner=request.user).first()
    memberships = Membership.objects.filter(user=request.user)
    managers = memberships.filter(role='Manager').values('studio_id')
    tasks = WorkItem.objects.filter(
        Q(project__studio__owner=request.user) | Q(project__studio_id__in=managers) |
        Q(assignee__user=request.user))
    team = TeamForm()
    studios = Studio.objects.filter(Q(owner=request.user)|Q(pk__in=managers))
    chosen = request.GET.get('studio')
    studio = get_object_or_404(studios,pk=chosen) if chosen and chosen.isdecimal() and len(chosen)<19 else studios.first()
    form = TaskForm(studio) if studio else None
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ('done','reopen'):
            task = get_object_or_404(tasks,pk=request.POST.get('task_id'))
            tasks.filter(pk=task.pk).update(done=action=='done')
        elif action == 'remove' and owner:
            get_object_or_404(owner.membership_set,pk=request.POST.get('member')).delete()
        elif action == 'member' and owner:
            team = TeamForm(request.POST)
            if team.is_valid():
                user = User.objects.filter(username=team.cleaned_data['username'],is_active=True).exclude(pk=request.user.pk).first()
                if user:
                    Membership.objects.update_or_create(studio=owner,user=user,defaults={'role':team.cleaned_data['role']})
                else:
                    team.add_error('username','Choose another registered account.')
        elif action == 'task' and studio:
            form = TaskForm(studio,request.POST)
            if form.is_valid():
                form.save()
        else:
            return HttpResponseForbidden()
        if not team.errors and not (form and form.errors):
            return redirect(request.get_full_path())
    today = timezone.localdate()
    rows = tasks.select_related('project__studio','assignee__user').order_by('project_id','milestone','due')
    return render(request,'work.html',dict(title='Team workspace',owner=owner,studio=studio,
        studios=studios,team=team,form=form,rows=rows,today=today,
        overdue=tasks.filter(done=False,due__lt=today).count(),finished=tasks.filter(done=True).count()))


@login_required
@require_POST
def issue(request,pk):
    q = get_object_or_404(Quotation,pk=pk,status='Accepted',enquiry__studio__owner=request.user)
    due = forms.DateField().to_python
    try:
        date = due(request.POST.get('due'))
    except forms.ValidationError:
        date = None
    if not date or date < timezone.localdate():
        return render(request,'quote.html',dict(title='Quotation',q=q,invalid_due=True))
    bill,_ = Invoice.objects.get_or_create(quote=q,defaults=dict(issuer=q.enquiry.studio.name,
        recipient=q.enquiry.email,due=date,total_paise=int(q.total*100)))
    return redirect('invoice',bill.pk)


class Payment(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ['amount','reference']

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError('Amount must be positive.')
        return amount


@login_required
def invoice(request,pk):
    bill = get_object_or_404(Invoice.objects.filter(Q(quote__enquiry__customer=request.user) |
        Q(quote__enquiry__studio__owner=request.user)),pk=pk)
    owner = bill.quote.enquiry.studio.owner_id == request.user.pk
    form = Payment()
    if request.method == 'POST':
        if not owner:
            return HttpResponseForbidden()
        form = Payment(request.POST)
        if form.is_valid():
            amount = int(form.cleaned_data['amount']*100)
            try:
                with transaction.atomic():
                    updated = Invoice.objects.filter(pk=pk,paid_paise__lte=F('total_paise')-amount).update(
                        paid_paise=F('paid_paise')+amount)
                    if updated:
                        form.instance.invoice = bill
                        form.save()
                        return redirect('invoice',pk)
                    form.add_error('amount','Amount exceeds the remaining balance.')
            except IntegrityError:
                form.add_error('reference','Reference already recorded on this invoice.')
            bill.refresh_from_db()
    return render(request,'invoice.html',dict(title='Invoice',bill=bill,owner=owner,form=form,
        today=timezone.localdate()))


def insights(studio):
    bills = list(Invoice.objects.filter(quote__enquiry__studio=studio).order_by('due'))
    today = timezone.localdate()
    billed = sum(b.total_paise for b in bills)
    paid = sum(b.paid_paise for b in bills)
    overdue = sum(b.balance for b in bills if b.due < today)
    tasks = WorkItem.objects.filter(project__studio=studio)
    return dict(bills=bills,collected=Decimal(paid)/100,outstanding=Decimal(billed-paid)/100,
        overdue=overdue,rate=round(100*paid/billed) if billed else 0,
        late=tasks.filter(done=False,due__lt=today).count(),today=today)
