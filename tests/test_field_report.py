"""Validate the public aggregate downloads against the bilingual article."""
import csv
from decimal import Decimal
from html import unescape
import json
from pathlib import Path
import re
import unittest

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'dist'
SLUG='b2b-cold-email-real-world-deliverability-reply-benchmark-2026'
CSV_PATH='/assets/buyernova-2026-12-13-{}.csv'


class FieldReport(unittest.TestCase):
    def read_group(self, group):
        with (ROOT/CSV_PATH.format(group).lstrip('/')).open(encoding='ascii') as f:
            rows=list(csv.reader(f))
        width=len(rows[0])
        for row in rows[1:]:
            self.assertEqual(len(row),width)
            self.assertRegex(row[0],r'^[a-z][a-z0-9_.]*$')
            self.assertTrue(all(re.fullmatch(r'\d+(\.\d+)?',v) for v in row[1:]))
        self.assertEqual(len({row[0] for row in rows[1:]}),len(rows)-1)
        return [[Decimal(v) for v in row[1:]] for row in rows[1:]]

    def test_denominators(self):
        b=self.read_group('bounces')
        self.assertEqual([row[:2]for row in b],[[774,48],[248,0],[229,5],[12,0]])
        for n,k,p in b:self.assertEqual(round(100*k/n,2),p)
        self.assertEqual(sum(r[0] for r in b),1263)
        self.assertEqual(sum(r[1] for r in b),53)
        self.assertEqual(round(100*sum(r[1] for r in b[1:])/sum(r[0] for r in b[1:]),2),Decimal('1.02'))
        inbound=self.read_group('inbound')
        self.assertEqual([row[:2]for row in inbound],[[20,9],[7,7],[7,6],[2,2]])
        self.assertEqual(sum(r[0]for r in inbound),36)
        self.assertEqual(sum(r[1]for r in inbound),24)  # category counts, not unique accounts
        for n,a,p in inbound:self.assertEqual(round(100*n/36,1),p)
        logs=self.read_group('diagnostics')
        self.assertEqual([r[0] for r in logs],[14,14,6,5,5,5,20])
        self.assertEqual(sum(r[0]for r in logs),69)
        for n,p in logs:self.assertEqual(round(100*n/69,1),p)
        groups=self.read_group('suffixes')
        self.assertEqual(len(groups),10)
        self.assertEqual([sum(col) for col in zip(*groups)],[1263,9,20])

    def test_visible_data_matches_structured_downloads_and_answers(self):
        for lang in ('','zh/'):
            source=(ROOT/lang/'docs'/(SLUG+'.html')).read_text(encoding='utf8')
            items=[]
            for data in re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>',source):
                block=json.loads(data)
                items.extend(block.get('@graph',[block]))
            datasets=[row for row in items if row['@type']=='Dataset']
            self.assertEqual(len(datasets),1)
            dist=datasets[0]['distribution']
            self.assertEqual(len(dist),4)
            urls=[CSV_PATH.format(g)for g in ('bounces','inbound','diagnostics','suffixes')]
            self.assertEqual([d['contentUrl']for d in dist],['https://buyernova.com'+u for u in urls])
            for d,u in zip(dist,urls):
                self.assertEqual(d['encodingFormat'],'text/csv')
                self.assertIn('href="'+u+'"',source)
            for i,url in enumerate(urls,start=1):
                self.assertRegex(source,r'<caption>[^<]*<a download href="'+re.escape(url)+r'">\['+str(i)+r'\]')
                self.assertIn('id="study-'+str(i)+'"',source)
            self.assertRegex(source,r'9 \+ 7 \+ 6 \+ 2 = 24')
            self.assertNotRegex(source,r'23 accounts overall|合计 23 个账号')
            self.assertIn('23 个独立回信域名' if lang else '23 distinct responding domains',source)
            for n,k in ((774,48),(489,5)):
                width=round(10000*k/n)
                self.assertIn('viewBox="0 0 700 13"',source)
                self.assertIn('height="13" width="{}"'.format(width),source)
            visible=unescape(re.sub(r'<[^>]*>',' ',re.sub(r'<script.*?</script>|<!--.*?-->','',source,flags=re.S)))
            visible=' '.join(visible.split())
            q=[i for i in items if i['@type']=='FAQPage']
            self.assertEqual(len(q),1)
            self.assertEqual(len(q[0]['mainEntity']),4)
            for a in q[0]['mainEntity']:
                self.assertIn(a['name'],visible)
                self.assertIn(a['acceptedAnswer']['text'],visible)
            for word in ('48/774','5/489','20','36','23','69','53','1,263','2026-11-30','2026-12-13'):
                self.assertIn(word,visible)
            self.assertNotRegex(visible,r'BN-F-\d|6\.1x|6\.1 倍|genuine commercial inquiries|真实商业询盘')


if __name__=='__main__':unittest.main()
