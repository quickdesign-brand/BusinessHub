from django.test import TestCase
from django.contrib.auth.models import User, Permission
from .models import Studio, Case, Photo, Collection, Review


class SupportTests(TestCase):
    def setUp(self):
        self.owner,self.staff,self.other = [User.objects.create_user(n)
                                            for n in ('designer','staff','customer')]
        self.staff.is_staff = True
        self.staff.save()
        self.staff.user_permissions.add(*Permission.objects.filter(content_type__app_label='directory',
            codename__in=['change_case','change_studio','change_review']))
        self.studio = Studio.objects.create(owner=self.owner,name='Demo',area='Madhapur',
                                             style='Modern',budget=5,bio='Interiors')
        self.client.force_login(self.owner)

    def test_private_case(self):
        self.client.post('/support/',dict(kind='Dispute',subject='Payment',details='Private issue',
                                          status='Resolved',response='fake'))
        case = Case.objects.get()
        self.assertEqual(case.status,'Open')
        self.assertContains(self.client.get('/support/'),'Private issue')
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get('/support/'),'Private issue')
        self.assertEqual(self.client.get('/admin/').status_code,302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get('/admin/').status_code,200)
        self.client.post(f'/admin/directory/case/{case.pk}/change/',dict(status='Resolved',response='Reviewed'))
        self.client.force_login(self.owner)
        self.assertContains(self.client.get('/support/'),'Reviewed')

    def test_verification(self):
        self.client.post('/support/',dict(kind='Verification',subject='Name',details='Public listing'))
        url = f'/admin/directory/case/{Case.objects.get().pk}/change/'
        self.client.force_login(self.staff)
        decision = dict(status='Resolved',response='Checked')
        self.assertEqual(self.client.post(url,decision).status_code,403)
        self.staff.user_permissions.add(Permission.objects.get(codename='verify_business'))
        self.assertEqual(self.client.post(url,decision).status_code,302)
        self.assertTrue(self.client.get('/').context['studios'][0]['verified'])
        self.client.force_login(self.owner)
        self.client.post('/studio/',dict(name='New',area='Madhapur',style='Modern',budget=5,bio='New'))
        self.assertFalse(self.client.get('/').context['studios'][0]['verified'])

    def test_moderation(self):
        review = Review.objects.create(studio=self.studio,customer=self.other,rating=5,comment='Test')
        photo = Photo.objects.create(studio=self.studio,jpeg=b'photo')
        group = Collection.objects.create(studio=self.studio,title='Portfolio')
        self.client.force_login(self.staff)
        self.client.post(f'/admin/directory/review/{review.pk}/change/',{'hidden':'on'})
        self.assertIsNone(self.client.get('/').context['studios'][0]['rating'])
        self.client.post(f'/admin/directory/studio/{self.studio.pk}/change/',{'hidden':'on'})
        self.assertFalse(self.client.get('/').context['studios'])
        self.assertFalse(self.client.get('/discover/').context['results'])
        for path in [f'/photos/{photo.pk}/',f'/collections/{group.key}/',f'/contact/{self.studio.pk}/']:
            self.assertEqual(self.client.get(path).status_code,404)
