from pathlib import Path
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from .models import Studio, Photo, Collection


class LibraryTests(TestCase):
    def setUp(self):
        self.owner=User.objects.create_user('design')
        self.client.force_login(self.owner)
        self.data=dict(name='Studio',area='Madhapur',style='Modern',budget=3,bio='Interiors')
        self.studio=Studio.objects.create(owner=self.owner,**self.data)

    def image(self,i):
        return SimpleUploadedFile('ref.jpg',Path(f'static/{i}.jpg').read_bytes())

    def test_batch_and_search(self):
        self.client.post('/studio/',dict(self.data,photos=[self.image(i) for i in range(7)]))
        self.assertEqual(Photo.objects.count(),7)
        self.client.post('/studio/',dict(self.data,photos=self.image(7)))
        self.assertEqual(Photo.objects.count(),8)
        p=Photo.objects.last()
        self.assertEqual(p.room,'Kitchen')
        result=self.client.post('/discover/',dict(reference=self.image(7)))
        self.assertEqual(result.context['results'][0]['url'],f'/photos/{p.pk}/')
        self.assertEqual(Photo.objects.count(),8)

    def test_collection(self):
        self.client.post('/library/',dict(action='create',title='New work',room='Bedroom'))
        group=Collection.objects.get()
        url=f'/collections/{group.key}/'
        guest=Client()
        self.assertContains(guest.get(url),'No photos')
        p=Photo.objects.create(studio=self.studio,room='Bedroom',jpeg=b'photo')
        self.assertContains(guest.get(url),f'/photos/{p.pk}/')
        self.client.post('/library/',dict(action='revoke',collection=group.pk))
        self.assertEqual(guest.get(url).status_code,404)

    def test_other_studio(self):
        other=Studio.objects.create(owner=User.objects.create_user('other'),**self.data)
        p=Photo.objects.create(studio=other,jpeg=b'other')
        for action in ['tag','create','remove']:
            response=self.client.post('/library/',dict(action=action,title='Work',photos=p.pk,room='Office'))
            self.assertEqual(response.status_code,400)
        self.assertFalse(Collection.objects.exists())
        p.refresh_from_db()
        self.assertEqual(p.room,'Other')

    def test_preferred_style(self):
        other=Studio.objects.create(owner=User.objects.create_user('other'),
                                    **{**self.data,'style':'Luxury'})
        for studio in [self.studio,other]:
            Photo.objects.create(studio=studio,jpeg=b'photo')
        response=self.client.post('/discover/',{'favorites':'4'})
        self.assertEqual(response.context['results'][0]['style'],'Luxury')
