"""Audit the published installer, static copies and download guidance together."""
from html import unescape
from pathlib import Path
import json,re,unittest
import xml.etree.ElementTree as ElementTree
from urllib.parse import urlsplit

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'dist'
STORAGE=re.compile(r"""vault\.sqlite|0\s*cloud\s+uploads?|zero[- ]cloud (?:data )?uploads?|(?:100% (?:local[- ]first privacy|local sqlite|本地 SQLite 隐私))|零云端上传|绝不上传(?:任何)?(?:第三方)?云端|verify zero cloud|zero crm uploads|客户数据 100% 留在本机|credentials never leave the device""",re.I)
INSTALL=re.compile(r'仍要运行|仍要打开|右键\s*→\s*「?打开|\b(?:open|run) anyway\b|right-click\s*→\s*open',re.I)
COHORT=re.compile(r'6\.1\s?(?:倍|[×x])|(?:cut|reduce|降至|从).{0,45}6\.20%.{0,29}1\.02%|6\.20%\s*(?:→|to\b|降至|降到)',re.I)


def output():
    names=[urlsplit(el.text).path for el in ElementTree.parse(ROOT/'sitemap.xml').iterfind('.//{*}loc')]
    for name in names:
        page=ROOT/(name.strip('/')+'.html' if name!='/' else 'index.html')
        yield name,page.read_text(encoding='utf-8')
    for name in ('llms-full.txt','llms.txt'):
        yield name,(ROOT/name).read_text(encoding='utf-8')


class Disclosures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages=dict(output())
        assert len(cls.pages)>175
    def clean(self,rx):
        errors=[]
        for name,s in self.pages.items():
            m=rx.search(unescape(s))
            if m:errors.append((name,m.group(0)[:64]))
        self.assertFalse(errors,f'{len(errors)} pages, first examples {errors[:3]}')

    def test_no_absolute_device_custody_or_wrong_storage(self):
        self.clean(STORAGE)
    def test_no_security_warning_override_in_site_copy(self):
        self.clean(INSTALL)
    def test_no_observational_to_causal_shortcut(self):
        self.clean(COHORT)
    def test_both_languages_describe_network_and_local_storage(self):
        for prefix in ('','/zh'):
            for endpoint in ('/privacy','/security'):
                source=self.pages[prefix+endpoint]
                for phrase in ('SQLite','SMTP','IMAP','Webhook','AI','5.1.0','Keychain','DPAPI','BN-F-0040'):
                    self.assertIn(phrase,source,prefix+endpoint)
                self.assertIn('旧' if prefix else 'fallback',source.lower())
    def test_download_has_signing_guidance(self):
        for prefix in ('','/zh'):
            source=self.pages[prefix+'/download']
            self.assertIn('SHA-256',source)
            self.assertIn('公证' if prefix else 'notariz',source)
            self.assertIn(prefix+'/security',source)
    def test_outcome_uses_observations_and_correct_units(self):
        guides=json.loads((BASE/'data/articles.json').read_text(encoding='utf-8'))
        field=next(v['slug']for v in guides if 'b2b-cold-email-real-world' in v['slug'])
        for prefix in ('','/zh'):
            h=self.pages[prefix+'/docs/'+field]
            for value in ('48/774','5/489','6.20%','1.02%','BN-F-0206','BN-F-0207','BN-F-0208'):
                self.assertIn(value,h)
            self.assertIn('因果' if prefix else 'caus',h.lower())

if __name__=='__main__': unittest.main()
