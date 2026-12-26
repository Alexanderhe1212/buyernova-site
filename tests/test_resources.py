"""Both languages must send forms through the same receipt path, even without JS."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    'cbm': ('container-cbm-load-calculator', 'container-packing-template'),
    'dhc': ('domain-health-checker', 'dns-fix-checklist'),
    'ecc': ('cold-email-deliverability-checker', 'cold-email-templates'),
    'dg': ('spf-dmarc-record-generator', 'spf-dmarc-records'),
    'ru': ('ramp-up-calculator', 'ramp-up-schedule-checklist'),
    'fq': ('export-quote-fob-cif-calculator', 'fob-cif-quote-template'),
    'mxv': ('mx-smtp-mailbox-verifier', 'mx-null-mx-triage-checklist'),
    'tco': ('export-crm-tco-calculator', 'export-crm-tco-worksheet'),
    'slc': ('b2b-email-subject-line-deliverability-checker', 'b2b-subject-line-checklist'),
    'spfi': ('spf-lookup-flattening-inspector', 'spf-10-lookup-audit-sheet'),
    'rua': ('dmarc-rua-aggregate-xml-reader', 'dmarc-rua-alignment-guide'),
    'ddp': ('icp-incoterms-landed-margin-calculator', 'incoterms-ddp-margin-sheet'),
}


class Forms(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.current = None
        self.resources = {}
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'form' and a.get('data-resource'):
            self.current = (a, {})
            self.resources[a['data-resource']] = self.current
        elif self.current and tag in ('textarea', 'input', 'select'):
            self.current[1][a.get('name')] = a

    def handle_endtag(self, tag):
        if tag == 'form':
            self.current = None


class ResourceRequests(unittest.TestCase):
    def test_all_requests_use_post_and_keep_calculator_inputs_private(self):
        for lang in ('en', 'zh'):
            for code, (slug, plan) in PAGES.items():
                with self.subTest(lang=lang, code=code):
                    path = ROOT / 'dist' / ('zh' if lang == 'zh' else '') / 'tools' / (slug+'.html')
                    source = path.read_text(encoding='utf8')
                    forms = Forms(source).resources
                    self.assertEqual(set(forms), {code})
                    form, fields = forms[code]
                    self.assertEqual(form['method'].lower(),'post')
                    self.assertEqual(form['action'],'/api/contact')
                    self.assertEqual(set(fields), {'email', '_gotcha', 'page_lang', 'plan', 'message'})
                    self.assertEqual(fields['plan']['value'], plan)
                    self.assertEqual(fields['page_lang']['value'], lang)
                    self.assertIn('/tools/'+slug,fields['message']['value'])
                    self.assertEqual(fields['email']['type'], 'email')
                    self.assertIn('required', fields['email'])
                    self.assertEqual(fields['email']['maxlength'], '200')
                    self.assertNotIn('return r.json();}}).then(function(d)',source)
                    self.assertIn(('已送达' if lang=='zh' else 'email delivery'), source)


if __name__ == '__main__':
    unittest.main()
