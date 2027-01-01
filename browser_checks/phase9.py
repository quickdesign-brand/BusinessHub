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

from django.test import override_settings
@override_settings(RAZORPAY_KEY_ID='',EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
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
    pages.append(p)
   a,b=pages
   for p,w in [(a,1366),(b,390)]:
    p.goto(self.live_server_url+'/plans/')
    p.get_by_text('Studio plans',exact=True).wait_for()
    assert p.evaluate('document.body.scrollWidth')==w
    assert p.locator('[name=plan]').count()==0
    p.goto(self.live_server_url+'/alerts/')
    p.locator('[name=email]').fill('staging@example.org')
    p.get_by_text('Request confirmation').click()
    p.get_by_text('Staging preview only',exact=False).wait_for()
    p.get_by_text('Disable alerts').click()
    assert p.evaluate('document.body.scrollWidth')==w
   print('Desktop and mobile plans, email preference preview and opt-out passed')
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
