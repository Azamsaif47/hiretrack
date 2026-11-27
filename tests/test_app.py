import tempfile
import unittest
from pathlib import Path
from app import create_app


class HireTrackTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=create_app({'TESTING':True,'SECRET_KEY':'test-only','DATABASE':str(Path(self.tmp.name)/'db'),'DEMO_MODE':False})
        self.client=self.app.test_client()

    def tearDown(self):self.tmp.cleanup()

    def post(self,path,data=None,client=None):
        client=client or self.client;client.get('/login')
        with client.session_transaction() as session:csrf=session['csrf']
        return client.post(path,data={**(data or {}),'csrf':csrf})

    def register(self,client=None,email='owner@example.com'):
        return self.post('/register',{'name':'Maya','email':email,'password':'a-long-test-password'},client)

    def application(self):
        self.register()
        response=self.post('/new',{'company':'Northstar','role':'Engineer','stage':'saved','follow_up':'2026-12-01'})
        self.assertEqual(response.status_code,302)
        return int(response.location.rsplit('/',1)[1])

    def test_auth_and_csrf(self):
        self.assertEqual(self.client.get('/').status_code,302)
        self.assertEqual(self.client.post('/new').status_code,403)
        self.register();self.assertEqual(self.client.get('/').status_code,200)
        self.post('/logout');self.assertEqual(self.client.get('/export').status_code,302)

    def test_owner_isolation(self):
        application=self.application()
        other=self.app.test_client();self.register(other,'other@example.com')
        self.assertEqual(other.get(f'/applications/{application}').status_code,404)
        self.assertEqual(self.post(f'/applications/{application}/stage',{'stage':'offer'},other).status_code,404)
        self.assertEqual(other.get('/export').json['applications'],[])

    def test_stages_and_notes(self):
        application=self.application()
        self.post(f'/applications/{application}/stage',{'stage':'interview'})
        self.post(f'/applications/{application}/notes',{'body':'Prepare system design examples.'})
        record=self.client.get('/export').json['applications'][0]
        self.assertEqual(record['stage'],'interview')
        self.assertEqual(record['activities'][-1]['body'],'Prepare system design examples.')
        self.assertEqual(self.client.get('/?stage=interview&q=Northstar').status_code,200)

    def test_interview_schedule_and_completion(self):
        application=self.application()
        data={'title':'Technical interview','day':'2026-12-02','time':'14:30','timezone':'America/Toronto'}
        self.assertEqual(self.post(f'/applications/{application}/interviews',data).status_code,302)
        self.post('/interviews/1/complete')
        self.assertEqual(self.client.get('/export').json['applications'][0]['interviews'][0]['completed'],1)
        data['timezone']='not/a-zone'
        self.assertEqual(self.post(f'/applications/{application}/interviews',data).status_code,400)
        data['timezone']='UTC';data['time']='29:00'
        self.assertEqual(self.post(f'/applications/{application}/interviews',data).status_code,400)

    def test_url_and_date_validation(self):
        self.register()
        data={'company':'Team','role':'Engineer','stage':'saved','url':'javascript:alert(1)'}
        self.assertEqual(self.post('/new',data).status_code,400)
        data['url']='https://jobs.example.com/role';data['follow_up']='2026-99-20'
        self.assertEqual(self.post('/new',data).status_code,400)
        data['follow_up']='2026-12-01'
        self.assertEqual(self.post('/new',data).status_code,302)

    def test_escaping_and_security_headers(self):
        application=self.application()
        self.post(f'/applications/{application}/notes',{'body':'<script>alert(1)</script>'})
        response=self.client.get(f'/applications/{application}')
        self.assertIn('&lt;script&gt;',response.text)
        self.assertEqual(response.headers['X-Frame-Options'],'DENY')
        self.assertEqual(self.client.get('/demo').status_code,404)


if __name__=='__main__':unittest.main()
