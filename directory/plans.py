import csv
import json
from datetime import timedelta
from decimal import Decimal

import razorpay
from requests.exceptions import RequestException
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Studio, PlanOrder, Receipt

PRICES = {'Pro':49900,'Business':149900}
ERRORS = (RequestException,razorpay.errors.BadRequestError,razorpay.errors.GatewayError,
          razorpay.errors.ServerError)


def enabled():
    return bool(settings.RAZORPAY_KEY_ID.startswith('rzp_test_') and
                settings.RAZORPAY_SECRET and settings.RAZORPAY_WEBHOOK)


def client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID,settings.RAZORPAY_SECRET))


def current(studio):
    return studio.planorder_set.filter(expires__gt=timezone.now()).order_by('-expires').first()


@login_required
def plans(request):
    studio = Studio.objects.filter(owner=request.user).first()
    return render(request,'plans.html',dict(title='Studio plans',studio=studio,enabled=enabled(),
        active=current(studio) if studio else None,
        orders=studio.planorder_set.order_by('-pk')[:10] if studio else []))


@login_required
@require_POST
def checkout(request):
    studio = get_object_or_404(Studio,owner=request.user,hidden=False)
    plan = request.POST.get('plan')
    if not enabled() or plan not in PRICES or current(studio):
        return HttpResponseForbidden()
    try:
        result = client().order.create({'amount':PRICES[plan],'currency':'INR'}, timeout=10)
    except ERRORS:
        messages.error(request,'Test checkout unavailable. Please try later.')
        return redirect('plans')
    order = PlanOrder.objects.create(studio=studio,order_id=result['id'],paise=PRICES[plan],plan=plan)
    return render(request,'checkout.html',dict(title='Test checkout',order=order,
        options={'key':settings.RAZORPAY_KEY_ID,'order_id':order.order_id,'amount':order.paise,
                 'currency':'INR','name':'Business Hub','description':plan+' · 30 days · Test'}))


def activate(order,payment_id):
    if not payment_id or len(payment_id)>100:
        return False
    if order.payment_id:
        return order.payment_id == payment_id
    payment = client().payment.fetch(payment_id,timeout=10)
    if (payment.get('id')!=payment_id or payment.get('order_id')!=order.order_id or
            payment.get('amount')!=order.paise or payment.get('currency')!='INR' or
            payment.get('status')!='captured' or payment.get('amount_refunded',0)):
        return False
    with transaction.atomic():
        studio = Studio.objects.select_for_update().get(pk=order.studio_id)
        order.refresh_from_db()
        if order.payment_id:
            return order.payment_id == payment_id
        if current(studio):
            return False
        now = timezone.now()
        return bool(PlanOrder.objects.filter(pk=order.pk,payment_id=None).update(
            payment_id=payment_id,activated=now,expires=now+timedelta(days=30)))


@login_required
@require_POST
def confirm(request,pk):
    order = get_object_or_404(PlanOrder,pk=pk,studio__owner=request.user)
    if not enabled():
        return HttpResponseForbidden()
    payment = request.POST.get('payment','')
    try:
        client().utility.verify_payment_signature({'razorpay_order_id':order.order_id,
            'razorpay_payment_id':payment,'razorpay_signature':request.POST.get('signature','')})
        ok = activate(order,payment)
    except (razorpay.errors.SignatureVerificationError,ValueError):
        return HttpResponseForbidden()
    except ERRORS:
        ok = False
    messages.info(request,'Test plan activated.' if ok else 'Awaiting confirmed capture. Check the plan status before retrying.')
    return redirect('plans')


@csrf_exempt
@require_POST
def webhook(request):
    if not enabled() or not request.headers.get('X-Razorpay-Signature'):
        return HttpResponseForbidden()
    try:
        body = request.body.decode()
        client().utility.verify_webhook_signature(body,request.headers['X-Razorpay-Signature'],
                                                   settings.RAZORPAY_WEBHOOK)
        event = json.loads(body)
        if event['event']=='payment.captured':
            payment = event['payload']['payment']['entity']
            order = PlanOrder.objects.filter(order_id=payment['order_id']).first()
            if order and not activate(order,payment['id']):
                return HttpResponse(status=409)
    except (ValueError,TypeError,KeyError,razorpay.errors.SignatureVerificationError):
        return HttpResponse(status=400)
    except ERRORS:
        return HttpResponse(status=503)
    return HttpResponse(status=204)


@login_required
def reports(request):
    studio = get_object_or_404(Studio,owner=request.user)
    plan = current(studio)
    if not plan:
        return HttpResponseForbidden()
    rows = Receipt.objects.filter(invoice__quote__enquiry__studio=studio).annotate(
        month=TruncMonth('recorded')).values('month').annotate(
        received=Sum('amount'),payments=Count('pk')).order_by('-month')
    if request.GET.get('format')=='csv':
        if plan.plan!='Business':
            return HttpResponseForbidden()
        response = HttpResponse(content_type='text/csv',headers={'Content-Disposition':'attachment; filename="collections.csv"'})
        writer = csv.writer(response)
        writer.writerow(['Month IST','Receipt count','Recorded INR'])
        for row in rows:
            writer.writerow([row['month'].strftime('%Y-%m'),row['payments'],format(row['received'],'.2f')])
        return response
    return render(request,'reports.html',dict(title='Collection trends',rows=rows,plan=plan))
