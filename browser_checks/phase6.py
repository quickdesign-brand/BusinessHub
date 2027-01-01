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
   a.goto(self.live_server_url+'/studio/')
   a.locator('input[type=file]').set_input_files([str(Path('static/7.jpg').resolve()),str(Path('static/8.jpg').resolve())])
   a.get_by_role('button',name='Publish interior design portfolio').click()
   a.wait_for_url('**/#studio-*')
   a.goto(self.live_server_url+'/library/')
   a.locator('[name=photos]').first.check()
   a.locator('[name=title]').fill('Shortlist')
   a.get_by_text('Create link').click()
   a.wait_for_url('**/collections/**')
   b.goto(a.url)
   assert b.locator('.grid img').count()==1
   b.goto(self.live_server_url+'/discover/')
   b.locator('[name=reference]').set_input_files(str(Path('static/7.jpg').resolve()))
   b.get_by_text('Find designs').click()
   b.get_by_text('Visual matches',exact=False).wait_for()
   assert b.locator('.grid h3').first.inner_text()=='Demo'
   assert b.evaluate('document.body.scrollWidth')==390
   print('Bulk upload, shared selection and mobile reference search OK')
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
