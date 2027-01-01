import json
from datetime import timedelta
from unittest.mock import patch
from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.core import mail
from django.utils import timezone
from .models import Studio, PlanOrder, Enquiry, Reply, AlertPreference


@override_settings(RAZORPAY_KEY_ID='rzp_test_demo',RAZORPAY_SECRET='example',
                   RAZORPAY_WEBHOOK='example_hook',EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class LaunchTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user('designer')
        self.customer=User.objects.create_user('client')
        self.studio=Studio.objects.create(owner=self.owner,name='Demo',area='Madhapur',
                                          style='Modern',budget=5,bio='Interior design')
        self.client.force_login(self.owner)
        self.provider=patch('directory.plans.client')
        self.gateway=self.provider.start().return_value
        self.addCleanup(self.provider.stop)
        self.gateway.order.create.return_value={'id':'order_test'}
        self.gateway.payment.fetch.return_value={'order_id':'order_test','id':'pay_test',
            'currency':'INR','amount':49900,'status':'captured'}

    def order(self,plan='Pro'):
        response=self.client.post('/plans/checkout/',{'plan':plan,'amount':1})
        self.assertContains(response,'Open test checkout')
        return PlanOrder.objects.get()

    @override_settings(RAZORPAY_KEY_ID='rzp_live_disabled')
    def test_live_disabled(self):
        self.assertEqual(self.client.post('/plans/checkout/',{'plan':'Business'}).status_code,403)
        self.gateway.order.create.assert_not_called()

    def test_access_and_expiry(self):
        order=self.order()
        self.assertEqual(order.paise,49900)
        self.assertEqual(self.client.get('/reports/').status_code,403)
        path=f'/plans/confirm/{order.pk}/'
        self.client.force_login(self.customer)
        self.assertEqual(self.client.post(path).status_code,404)
        self.client.force_login(self.owner)
        self.client.post(path,{'payment':'pay_test','signature':'mock'})
        self.assertContains(self.client.get('/reports/'),'Monthly collections')
        self.assertEqual(self.client.get('/reports/?format=csv').status_code,403)
        PlanOrder.objects.update(expires=timezone.now()-timedelta(seconds=1))
        self.assertEqual(self.client.get('/reports/').status_code,403)

    def test_verified_webhook(self):
        order=self.order('Business')
        body=json.dumps({'event':'payment.captured','payload':{'payment':{'entity':{
            'id':'pay_test','order_id':'order_test'}}}})
        def send():
            return self.client.post('/plans/webhook/',body,content_type='application/json',
                                    HTTP_X_RAZORPAY_SIGNATURE='mock')
        self.assertEqual(send().status_code,409)
        self.gateway.payment.fetch.return_value['amount']=149900
        self.assertEqual(send().status_code,204)
        order.refresh_from_db()
        self.assertIsNotNone(order.expires)
        self.assertEqual(send().status_code,204)
        self.assertEqual(PlanOrder.objects.get().expires,order.expires)
        self.assertContains(self.client.get('/reports/?format=csv'),'Recorded INR')

    def test_signature_rejection(self):
        order=self.order()
        self.provider.stop()
        response=self.client.post(f'/plans/confirm/{order.pk}/',{'payment':'pay_test','signature':'wrong'})
        self.assertEqual(response.status_code,403)
        self.assertEqual(self.client.post('/plans/webhook/','{}',content_type='application/json',
                         HTTP_X_RAZORPAY_SIGNATURE='wrong').status_code,400)
        self.assertIsNone(PlanOrder.objects.get().activated)

    def test_email_consent(self):
        self.client.post('/alerts/',{'email':'studio@example.org'})
        link=mail.outbox[0].body.splitlines()[-1]
        with self.captureOnCommitCallbacks(execute=True):
            item=Enquiry.objects.create(customer=self.customer,studio=self.studio,
                message='Private requirements',email='buyer@example.org')
        self.assertEqual(len(mail.outbox),1)
        self.client.post(link)
        self.assertTrue(AlertPreference.objects.get().confirmed)
        with self.captureOnCommitCallbacks(execute=True):
            Reply.objects.create(enquiry=item,author=self.customer,body='Private message')
        self.assertEqual(len(mail.outbox),2)
        self.assertNotIn('Private message',mail.outbox[-1].body)
        self.client.post('/alerts/',{'disable':'1'})
        with self.captureOnCommitCallbacks(execute=True):
            Reply.objects.create(enquiry=item,author=self.customer,body='Another message')
        self.assertEqual(len(mail.outbox),2)
