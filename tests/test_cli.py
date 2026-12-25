import contextlib
import io
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from voiceid.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.p = self.folder/'studio'
        self.d = self.folder/'desk'
        self.x = Path(__file__).resolve().parents[1]/'examples'

    def call(self,*args,code=0):
        out,err = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(main(list(map(str,args))),code,err.getvalue()+out.getvalue()[:300])
        return err.getvalue() if code==2 else out.getvalue()

    def fit(self):
        self.call('build', self.x/'studio.jsonl','--out', self.p)
        self.assertTrue((self.p/'evidence.md').exists())

    def test_build_check(self):
        self.fit()
        self.call('build', self.x/'studio.jsonl','--out', self.p,code=2)
        args=['--register','customer','--brief',self.x/'brief.json']
        r=json.loads(self.call('check',self.p,self.x/'draft.txt',*args,code=1))
        self.assertEqual(len(r['fidelity']),4)
        self.assertIn('wait for a pickup email', self.call('brief',self.p,*args))
        self.assertNotIn('July 18',self.call('brief',self.p,*args))
        self.assertIn('customer',self.call('brief',self.p,'--register','customer'))
        self.call('brief',self.p,'--register','unknown',code=2)
        self.call('check',self.p,self.x/'draft.txt','--register','customer')
        self.call('check',self.p,self.x/'draft.txt','--register','social','--home',self.d,code=2)
        (self.p/'profile.json').write_text('{}')
        self.call('brief',self.p,*args,code=2)

    def test_learning_roundtrip(self):
        self.fit()
        self.d.mkdir()
        shutil.copyfile(self.x/'edits.jsonl',self.d/'edits.jsonl')
        args=['--register','customer']
        p=self.folder/'review.json'
        self.call('learn',self.d/'edits.jsonl',*args,'--out',p)
        self.assertEqual(len(json.loads(p.read_text())['rules']),2)
        check=['check', self.p, self.x/'draft.txt',*args]
        self.assertFalse(json.loads(self.call(*check,'--policy',p))['edits'])
        proposal=json.loads(self.call('weekly',self.d,*args))
        one,two=[r['id'] for r in proposal['rules']]
        self.call('review',self.d,proposal['candidate_id'],'--accept',one,'--reject',one,code=2)
        self.call('review',self.d,proposal['candidate_id'],'--accept',one,'--reject',two)
        self.assertTrue(json.loads(self.call(*check,'--home',self.d,code=1))['edits'])
        self.assertIn('excited to announce',self.call('brief',self.p,*args,'--home',self.d))
        self.call('rollback',self.d)
        self.assertFalse(json.loads(self.call(*check,'--home',self.d))['edits'])
        self.call('correct',self.d,*args,'--before',self.x/'draft.txt','--after',self.x/'brief.json')
        out=self.folder/'week.plist'
        self.call('schedule',self.d,*args,'--out',out)
        spec=plistlib.loads(out.read_bytes())
        self.assertIn('-I',spec['ProgramArguments'])

    def test_subprocess(self):
        out=subprocess.run([sys.executable,'-m','voiceid','demo','--out',str(self.p)],
                           capture_output=True,text=True,cwd=self.x.parent)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertIn('July 18',out.stdout)
        self.assertIn('8',out.stdout)
        self.assertTrue((self.p/'studio'/'profile.json').exists())
        self.assertFalse(json.loads((self.p/'desk'/'weekly.json').read_text())['state']['history'])

    def test_demo(self):
        self.assertIn('July 18',self.call('demo','--out',self.p))
        self.call('demo','--out',self.p,code=2)
        self.call('brief',self.p/'studio','--register','essay','--out',self.p/'writing.md')
        self.assertIn('essay',(self.p/'writing.md').read_text())

    def test_profile_and_protected_quotation(self):
        self.fit()
        model=self.p/'profile.json'
        saved=json.loads(model.read_text())
        brief=self.folder/'quotes.json'
        wording="We're excited to announce your place."
        brief.write_text(json.dumps({'facts':wording,'protected_quotes':[wording]}))
        letter=self.folder/'invite.txt'
        letter.write_text(wording)
        policy=self.folder/'local.json'
        self.call('learn',self.x/'edits.jsonl','--register','customer','--out',policy)
        explicit=json.loads(policy.read_text())
        explicit['rules'][0]['approved']=True
        policy.write_text(json.dumps(explicit))
        args=['check',self.p,letter,'--register','customer','--brief',brief,'--policy',policy]
        self.assertFalse(json.loads(self.call(*args))['edits'])
        letter.write_text(wording+"\nWe're excited to announce a change.")
        self.assertEqual([i['line'] for i in json.loads(self.call(*args,code=1))['edits']],[2])
        info=saved['registers']['customer']
        for key,x in [('stats',list(info['stats'])),('contrast',{'unknown':True}),('moves','hello')]:
            copy={**info,key:x}
            model.write_text(json.dumps({**saved,'registers':{'customer':copy}}))
            self.call(*args,code=2)
