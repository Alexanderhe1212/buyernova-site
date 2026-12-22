"""Customer-facing checkout disclosures, pricing and clean calculator exports."""
import csv
import json
import re
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
ARTS = json.loads((ROOT/'data/articles.json').read_text(encoding='utf-8'))
BRAND = json.loads((ROOT/'config/brand.json').read_text(encoding='utf-8'))


def page(name, lang):
    folder = DIST/'zh' if lang == 'zh' else DIST
    return (folder/(name+'.html')).read_text(encoding='utf-8')


class CustomerEvidence(unittest.TestCase):
    def test_public_product_version_and_sender_limits(self):
        data = json.loads((ROOT/'data/products.json').read_text(encoding='utf-8'))
        app = next(x for x in data if x['id'] == 'buyer-radar')
        self.assertEqual(app['version'], BRAND['downloads']['latestVersion'])
        for lang in ('en','zh'):
            products = page('products',lang)
            self.assertNotRegex(products, r'严锁品牌|发满当日上限后由|Multi-Brand Sender Isolation')
            self.assertIn('/docs/multi-brand-sender-relay-and-sent-mail-ledger-crm',products)
            self.assertIn('BreadcrumbList',products)
            price = page('pricing',lang)
            self.assertNotRegex(price, r'10-SECOND PLAN MATCHER|10 秒方案匹配')
            self.assertRegex(price, r'contact support|联系支持|联系客服')
            self.assertIn('BN-F-0247',price)

    def test_device_terms_before_payment_and_neutral_receipt(self):
        for lang in ('en','zh'):
            form = page('activate',lang)
            returned = page('activate/success',lang)
            for html in (form,returned,page('pricing',lang)):
                self.assertIn('<meta name="referrer" content="no-referrer">',html)
            self.assertLess(form.index('id="machineCodeInput"'),form.index('id="btnOnlineCheckout"'))
            self.assertLess(form.index('id="bindingTiming"'),form.index('id="btnOnlineCheckout"'))
            self.assertIn('BN-F-0256',form)
            self.assertRegex(form, r'18 characters|共 18 位')
            self.assertRegex(form, r'at payment confirmation|付款确认时')
            self.assertIn('noindex',returned)
            self.assertNotRegex(returned,r'Payment (Successful|received)|付款成功|3–15')
            self.assertRegex(returned,r'id="orderStatusText"[^>]*role="status"')
            self.assertIn('id="orderPassSteps"',returned)
            self.assertRegex(returned,r'<textarea id="orderCode"[^>]*aria-label="[^"]+"')
            self.assertIn('id="orderCopyStatus" role="status"',returned)

    def test_industry_examples_are_recomputable(self):
        cases = [('packaging-printing-export-buyer-discovery-guide',
                  ['1,200','2,550','1.20','1.02','0.18','1,350']),
                 ('handle-b2b-export-price-objections-without-discounting-guide',
                  ['2,950','2,800','2,720','1.475','80'])]
        self.assertEqual([Decimal('0.90')*q+300 for q in (1000,2500)], [1200,2550])
        self.assertEqual(2000*(Decimal('1.25')+Decimal('0.15'))+150, 2950)
        self.assertEqual(2000*Decimal('1.36')+230, 2950)
        for slug,values in cases:
            for lang in ('en','zh'):
                body = page('docs/'+slug,lang)
                for value in values:
                    self.assertIn(value,body, (slug,lang,value))
                toc = re.findall(r'href="#([^"]+)"',body)
                for anchor in toc:
                    self.assertEqual(body.count('id="'+anchor+'"'),1,(slug,lang,anchor))

    def test_worksheet_is_fictional_and_safe_to_open(self):
        for lang in ('en','zh'):
            name='buyer-evidence-v1-'+lang+'.csv'
            path=DIST/'assets'/name
            self.assertTrue(path.read_bytes().startswith(bytes.fromhex('efbbbf')))
            self.assertEqual(path.read_bytes(),(ROOT/'public/assets'/name).read_bytes())
            with path.open(encoding='utf-8-sig',newline='') as f:
                rows=list(csv.reader(f))
            self.assertEqual(len(rows),16)
            self.assertRegex(' '.join(rows[0]),r'虚构|fictional')
            for i,row in enumerate(rows):
                self.assertEqual(len(row),7)
                if i:
                    self.assertEqual(row[-2:],['',''])
                for cell in row:
                    self.assertFalse(cell.lstrip().startswith(('=','+','-','@')))
                    self.assertNotRegex(cell,r'[\r\n\t]|https?://|@')
            related=[a for a in ARTS if name in a['bodyHtml'+lang.title()]]
            self.assertEqual(len(related),3)
            for a in related:
                self.assertIn('/assets/'+name,page('docs/'+a['slug'],lang))

    def test_visible_values_do_not_merge_in_plain_text(self):
        for lang in ('en','zh'):
            article=page('docs/b2b-cold-email-real-world-deliverability-reply-benchmark-2026',lang)
            plain=re.sub(r'<[^>]+>', '', article)
            for invalid in ('48/7746.20%', '5/4891.02%'):
                self.assertNotIn(invalid,plain)
            html=page('alternatives/apollo',lang)
            self.assertNotRegex(html,r'class="cell-label">BuyerNova</span>[^<\s]')


if __name__ == '__main__':
    unittest.main()
