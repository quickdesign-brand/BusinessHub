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
  buyer=User.objects.create_user('customer',is_staff=True,is_superuser=True)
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
   for user,w in [(owner,390),(buyer,1366)]:

    p=browser.new_page(viewport={'width':w,'height':850})
    p.on('pageerror',lambda exc:print(exc))
    p.context.add_cookies([dict(name='sessionid',value=keys[user],url=self.live_server_url)])
    p.goto(self.live_server_url)
    p.set_default_timeout(9000)
    pages.append(p)
   a,b=pages
   a.goto(self.live_server_url+'/support/?kind=Verification')
   a.locator('#id_subject').fill('Check business')
   a.locator('#id_details').fill('Example public listing')
   a.get_by_text('Submit case').click()
   a.get_by_text('Check business').wait_for()
   b.goto(self.live_server_url+'/admin/')
   b.get_by_text('Review support queue').click()
   b.get_by_text('Check business').wait_for()
   b.locator('#result_list tbody th a').first.click()
   b.locator('#id_status').select_option('Resolved')
   b.locator('#id_response').fill('Example name checked')
   b.locator('[name=_save]').click()
   b.get_by_text('successfully',exact=False).wait_for()
   a.reload()
   a.get_by_text('Example name checked').wait_for()
   assert a.evaluate('document.body.scrollWidth')==390
   print('Mobile verification submission, staff decision and requester response OK')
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
