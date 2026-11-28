"""不联网验证 AIBOT Skill 桥接器的基础安全与路由。"""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'stock.py'
spec = importlib.util.spec_from_file_location('aibot_stock',SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class StockSkillOfflineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='aibot_stock_test_')
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.env = {**os.environ, 'AIBOT_STOCK_HOME':str(self.home), 'PYTHONIOENCODING':'utf-8'}

    def invoke(self,*args):
        return subprocess.run([sys.executable,str(SCRIPT),*args],capture_output=True,text=True,encoding='utf-8',env=self.env)

    def fake_vibe(self):
        root=self.home/'vendor'/'Vibe-Research'
        (root/'datasources').mkdir(parents=True)
        (root/'.agents/skills/data-access/scripts').mkdir(parents=True)
        reg={'endpoints':[{'id':'fetch_quote','title':'模拟行情测试端点','market':['CN'],'layer':'行情','source':'mock','compliance':'S','enabled':True,'symbol_kind':'cn6'},
                          {'id':'disabled_quote','title':'禁用数据','market':['CN'],'enabled':False,'source':'X'},
                          {'id':'us_quote','title':'美股行情','market':['US'],'enabled':True,'source':'Y'}]}
        (root/'datasources/registry.json').write_text(json.dumps(reg,ensure_ascii=False),encoding='utf-8')
        stub = '''import argparse, pathlib, json, sys
p=argparse.ArgumentParser(); p.add_argument('--endpoint');p.add_argument('--symbol');p.add_argument('--args');p.add_argument('--out-dir');p.add_argument('--timeout');a=p.parse_args()
out=pathlib.Path(a.out_dir)/'fetch';out.mkdir(parents=True,exist_ok=True)
status='partial' if a.symbol=='000002' else 'ok'
r={'status':status,'symbol':a.symbol,'market':'CN','fetched_at':'2026-10-29T00:00:00Z','primary_source':'mock','evidence':[{'value':1,'source':'mock'}],'missing':(['missing_field'] if status=='partial' else []),'errors':[]}
(out/(a.endpoint+'.json')).write_text(json.dumps(r),encoding='utf-8');sys.exit(2 if status=='partial' else 0)
'''
        (root/'.agents/skills/data-access/scripts/fetch_endpoint.py').write_text(stub,encoding='utf-8')

    def test_status_never_claims_preinstall_complete(self):
        r=self.invoke('status'); self.assertEqual(r.returncode,0); self.assertFalse(json.loads(r.stdout)['installed'])

    def test_plan_no_network(self):
        r=self.invoke('setup','--plan');self.assertEqual(r.returncode,0); self.assertTrue(json.loads(r.stdout)['downloads_require_network'])

    def test_endpoints_real_registry_and_filter(self):
        self.fake_vibe()
        r=self.invoke('endpoints','--market','CN','--query','行情')
        self.assertEqual(r.returncode,0)
        d=json.loads(r.stdout)
        self.assertEqual(d['matched'],1);self.assertEqual(d['endpoints'][0]['id'],'fetch_quote')
        r=self.invoke('endpoints','--market','US')
        self.assertEqual(json.loads(r.stdout)['endpoints'][0]['id'],'us_quote')

    def test_fetch_real_subprocess_and_own_output(self):
        self.fake_vibe()
        r=self.invoke('fetch','--endpoint','fetch_quote','--symbol','600519','--market','CN')
        self.assertEqual(r.returncode,0,r.stderr)
        d=json.loads(r.stdout)
        self.assertEqual(d['status'],'ok');self.assertTrue(Path(d['report_file']).is_file())

    def test_fetch_partial_remains_partial(self):
        self.fake_vibe()
        r=self.invoke('fetch','--endpoint','fetch_quote','--symbol','000002')
        self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['status'],'partial')

    def test_fetch_unknown_endpoint_rejected(self):
        self.fake_vibe()
        r=self.invoke('fetch','--endpoint','made_up','--symbol','600519')
        self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['error'],'unknown_endpoint')

    def test_disabled_endpoint_rejected(self):
        self.fake_vibe()
        r=self.invoke('fetch','--endpoint','disabled_quote','--symbol','600519')
        self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['error'],'disabled_endpoint')

    def test_unsafe_archive_rejected(self):
        pkg=self.home/'malicious.zip'
        with zipfile.ZipFile(pkg,'w') as f:
            f.writestr(f"a-stock-data-{mod.REPOSITORIES['a-stock-data']['sha']}/../bad.txt",'danger')
        with self.assertRaises(ValueError):mod.safe_extract(pkg,self.home/'extract','a-stock-data')

if __name__=='__main__': unittest.main(verbosity=2)
