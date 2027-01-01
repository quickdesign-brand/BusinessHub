import os,sys
sys.path.insert(0,os.getcwd())
os.environ['DJANGO_SETTINGS_MODULE']='hub.settings'
import django
django.setup()
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test.runner import DiscoverRunner
from django.contrib.auth.models import User
from directory.models import Studio,Enquiry
from playwright.sync_api import sync_playwright

class Browser(StaticLiveServerTestCase):
 def test_live(self):
  owner=User.objects.create_user('designer')
  buyer=User.objects.create_user('customer')
  studio=Studio.objects.create(owner=owner,name='Demo',area='Madhapur',style='Modern',budget=5,bio='home')
  item=Enquiry.objects.create(customer=buyer,studio=studio,email='demo@example.org',message='kitchen')
  from pathlib import Path
  studio.photo_set.create(jpeg=Path('static/1.jpg').read_bytes())
  keys={}
  from django.test import Client
  for user in [owner,buyer]:
   c=Client()
   c.force_login(user)
   keys[user]=c.cookies['sessionid'].value
  with sync_playwright() as pw:
   browser=pw.chromium.launch(channel='chrome')
   pages=[]
   for user,w in [(owner,1366),(buyer,390)]:

    p=browser.new_page(viewport={'width':w,'height':850})
    p.on('pageerror',lambda exc:print(exc))
    p.context.add_cookies([dict(name='sessionid',value=keys[user],url=self.live_server_url)])
    p.goto(self.live_server_url)
    p.set_default_timeout(9000)
    p.locator('#mapToggle').click()
    assert p.locator('.studioPin').count()==6
    p.locator('#q').fill('Modern')
    assert p.locator('.studioPin').count()==1
    p.locator('.studioPin').click()
    p.locator('.pinMenu button').first.click()
    assert p.locator('dialog').is_visible()
    p.locator('.leaflet-tile-loaded').first.wait_for()
    print(w,'map, filter, popup OK',p.locator('#mapNote').inner_text())
    p.goto(self.live_server_url+f'/inbox/{item.pk}/')
    assert p.evaluate('document.body.scrollWidth')==w
    pages.append(p)
   a,b=pages
   b.locator('[name=body]').fill('Keep this draft')
   a.locator('[name=body]').fill('Sample reply')
   a.get_by_text('Send reply').click()
   b.get_by_text('Sample reply').wait_for()
   assert b.locator('[name=body]').input_value()=='Keep this draft'
   print('Draft preserved across automatic reply delivery')
   browser.close()

if __name__=='__main__':
 import unittest
 runner=DiscoverRunner(interactive=False)
 old=runner.setup_databases()
 try:
  result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Browser))
  sys.exit(not result.wasSuccessful())
 finally:
  runner.teardown_databases(old)
