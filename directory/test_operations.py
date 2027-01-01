from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Enquiry, Invoice, Membership, Quotation, Studio, WorkItem


class OperationsTests(TestCase):
    def setUp(self):
        self.owner,self.buyer,self.worker,self.manager = [
            User.objects.create_user(u) for u in ('owner','buyer','worker','manager')]
        self.studio = Studio.objects.create(owner=self.owner,name='Example',area='Madhapur',
            style='Modern',budget=5,bio='Living spaces')
        self.item = Enquiry.objects.create(studio=self.studio,customer=self.buyer,
            email='buyer@example.org',message='Private brief')
        self.today = timezone.localdate()
        self.quote = Quotation.objects.create(enquiry=self.item,total='100.01',
            terms='Installation',valid_until=self.today,status='Accepted')
        self.issue = f'/quotes/{self.quote.pk}/issue/'
        self.client.force_login(self.owner)

    def test_team(self):
        for username,role in [('worker','Member'),('manager','Manager')]:
            self.client.post('/work/',dict(action='member',username=username,role=role))
        member = Membership.objects.get(user=self.worker)
        self.client.force_login(self.manager)
        data = dict(action='task',project=self.item.pk,milestone='Design',task='Measure',
                    assignee=member.pk,due=self.today)
        self.client.post('/work/',data)
        task = WorkItem.objects.get()
        self.client.post('/work/',dict(data,assignee='',task='Private task'))
        self.client.force_login(self.worker)
        page = self.client.get('/work/')
        self.assertContains(page,'Measure')
        self.assertNotContains(page,'Private task')
        self.assertNotContains(page,'Private brief')
        self.assertEqual(self.client.post('/work/',data).status_code,403)
        self.client.post('/work/',dict(action='done',task_id=task.pk))
        task.refresh_from_db()
        self.assertTrue(task.done)
        self.client.force_login(self.owner)
        self.client.post('/work/',dict(action='remove',member=member.pk))
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post('/work/',dict(action='reopen',task_id=task.pk)).status_code,404)

    def test_billing(self):
        self.assertContains(self.client.get(f'/quotes/{self.quote.pk}/'),'Issue invoice')
        self.client.post(self.issue,dict(due=self.today))
        self.client.post(self.issue,dict(due=self.today))
        bill = Invoice.objects.get()
        url = f'/invoices/{bill.pk}/'
        for amount,ref in [('40.01','first'),('40.01','first'),('60.01','too much'),('-1','bad')]:
            self.client.post(url,dict(amount=amount,reference=ref))
        bill.refresh_from_db()
        self.assertEqual(bill.balance,60)
        self.assertEqual(bill.receipt_set.count(),1)
        self.assertEqual(self.client.get('/business/').context['stats']['outstanding'],60)
        self.assertContains(self.client.get('/work/'),'Save team role')
        self.client.force_login(self.buyer)
        self.assertContains(self.client.get(url),'Partially paid')
        self.assertEqual(self.client.post(url,dict(amount=60,reference='next')).status_code,403)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(self.owner)
        self.client.post(url,dict(amount=60,reference='next'))
        self.assertContains(self.client.get(url),'Paid')
        self.assertEqual(self.client.get('/business/').context['stats']['rate'],100)

    def test_invalid_issue(self):
        self.client.post(self.issue,dict(due=self.today-timedelta(days=1)))
        self.quote.status='Pending'
        self.quote.save()
        self.assertEqual(self.client.post(self.issue,dict(due=self.today)).status_code,404)
        self.assertFalse(Invoice.objects.exists())
