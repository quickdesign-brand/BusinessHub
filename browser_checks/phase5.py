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
    pages.append(p)
   a,b=pages
   a.goto(self.live_server_url+'/business/')
   a.locator('.leadrow').click()
   a.locator('#id_notes').fill('Private note')
   a.get_by_text('Save changes').click()
   a.locator('#id_valid_until').fill('2035-12-31')
   a.locator('#id_terms').fill('Installation included')
   a.locator('#id_form-0-description').fill('Wardrobe')
   a.locator('#id_form-0-quantity').fill('2')
   a.locator('#id_form-0-rate').fill('14200')
   a.get_by_text('Send quotation').click()
   a.get_by_text('Print / Save PDF').wait_for()
   b.goto(self.live_server_url+f'/inbox/{item.pk}/')
   b.get_by_text('Quotation #').click()
   assert b.evaluate('document.body.scrollWidth')==390
   b.on('dialog',lambda d:d.accept())
   b.get_by_text('Accept quotation').click()
   b.get_by_text('Accepted',exact=True).wait_for()
   a.goto(self.live_server_url+'/business/')
   a.locator('.leadrow').filter(has_text='In progress').wait_for()
   print('Quotation delivered and accepted, project activated')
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
