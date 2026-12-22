"""Keep the bilingual research pages, handoff files and schema in sync."""
from html import unescape, escape
import json
from pathlib import Path
import re
import unittest

BASE = Path(__file__).resolve().parents[1]
DIST = BASE / 'dist'
DATA = json.loads((BASE / 'data/markets.json').read_text())
CASES = DATA['routes']


def page(prefix, route=None):
    key = prefix + '/solutions' + ('/' + route['slug'] if route else '')
    path = DIST / key.lstrip('/')
    flat = path.with_suffix('.html').read_text()
    assert flat == (path / 'index.html').read_text()
    return flat


def schema(text, kind):
    graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)[1])['@graph']
    return next(g for g in graph if g['@type'] == kind)


class MarketGuides(unittest.TestCase):
    def test_browse_without_scripts(self):
        self.assertEqual(len(CASES), len({v['slug'] for v in CASES}))
        self.assertEqual({key for c in CASES for key in c['refs']}, set(DATA['sources']))
        for lang, prefix in enumerate(('/zh', '')):
            html = page(prefix)
            links = schema(html, 'CollectionPage')['mainEntity']['itemListElement']
            self.assertEqual(len(links), len(CASES))
            for case in CASES:
                href = prefix + '/solutions/' + case['slug']
                self.assertTrue(any(row['url'].endswith(href) for row in links))
                self.assertIn(f'href="{href}"', html)
                self.assertIn(escape(case['caseTitle'][lang]), html)

    def test_exercises_sources_and_deep_links(self):
        for lang, prefix in enumerate(('/zh', '')):
            for c in CASES:
                text = page(prefix, c)
                self.assertEqual(unescape(re.search(r'<h1[^>]*>(.+?)</h1>', text)[1]), c['heading'][lang])
                self.assertEqual(len(c['choices']), 3)
                cases = re.findall(r'<details [^>]*data-review="([^"]+)"[^>]*>(.*?)</details>', text, re.S)
                self.assertEqual(len(cases), 3, c['slug'])
                self.assertEqual(sum(key == 'pass' for key, _ in cases), 1)
                for i, (key, body) in enumerate(cases):
                    self.assertEqual(key == 'pass', c['correct'] == i)
                    self.assertIn(escape(c['choices'][i][1][lang]), body)
                for anchor in c['ids']:
                    self.assertEqual(text.count(' id="' + anchor + '"'), 1)
                self.assertIn(f'href="{prefix}{c["route"]}"', text)
                for ref in c['refs']:
                    url = DATA['sources'][ref]['url']
                    self.assertTrue(url.startswith('https://'))
                    self.assertIn(f'href="{escape(url)}"', text)

    def test_visible_answers_match_faq_data(self):
        for lang, prefix in enumerate(('/zh', '')):
            for c in CASES:
                text = page(prefix, c)
                entries = schema(text, 'FAQPage')['mainEntity']
                self.assertEqual(len(entries), len(c['faq']))
                for entry, (q, a) in zip(entries, c['faq']):
                    self.assertEqual(entry['name'], q[lang])
                    self.assertEqual(entry['acceptedAnswer']['text'], a[lang])
                    self.assertIn(escape(a[lang]), text)
                    self.assertIn(escape(q[lang]), text)

    def test_worked_examples_show_limits_and_sources(self):
        for lang, prefix in enumerate(('/zh','')):
            headings=set()
            for c in CASES:
                self.assertIn('worked',c,c['slug'])
                ex=c['worked']
                text=page(prefix,c)
                self.assertEqual(text.count('href="#case-review"'),1)
                example=text.split(' id="case-review"',1)[1].split('</section>',1)[0]
                self.assertIn(('虚构' if prefix else 'Fictional'),example)
                self.assertIn(('算例结论' if prefix else 'Worked example result'),example)
                self.assertLess(example.index('class="rs-result"'),example.index('<h3>'))
                self.assertEqual(example.count('<tr>'),4)
                self.assertEqual(example.count('<li>'),3)
                self.assertEqual(example.count('class="bn-column"'),6)
                self.assertEqual(len(ex['rows']),3)
                self.assertEqual(len(ex['steps']),3)
                headings.add(ex['title'][lang])
                for row in ex['rows']:
                    self.assertEqual(len(row),3)
                    for label in row:
                        self.assertEqual(len(label),2)
                        self.assertIn(escape(label[lang]),example)
                for label in ex['steps']+[ex['title'],ex['context'],ex['takeaway']]:
                    self.assertEqual(len(label),2)
                    self.assertIn(escape(label[lang]),example)
                self.assertNotIn('href="mailto:',example)
            self.assertEqual(len(headings),len(CASES))

    def test_guide_metadata_matches_cited_sources_and_exercises(self):
        for lang,prefix in enumerate(('/zh','')):
            for c in CASES:
                text=page(prefix,c)
                doc=schema(text,'Article')
                self.assertEqual(doc['headline'],c['heading'][lang])
                self.assertEqual(doc['description'],c['intro'][lang])
                self.assertEqual(doc['url'],'https://buyernova.com'+prefix+'/solutions/'+c['slug'])
                self.assertEqual(doc['inLanguage'],['zh-Hans','en'][lang])
                self.assertRegex(doc['dateModified'],r'^\d{4}-\d{2}-\d{2}$')
                self.assertIn(doc['dateModified'],text.split('class="rs-heading"',1)[1])
                self.assertEqual(doc['publisher']['@id'],'https://buyernova.com/#organization')
                self.assertEqual([(u['name'],u['url']) for u in doc['citation']],
                    [(DATA['sources'][k]['label'][lang],DATA['sources'][k]['url']) for k in c['refs']])
                self.assertEqual([part['name'] for part in doc['hasPart']],[c['caseTitle'][lang],c['worked']['title'][lang]])
                for part in doc['hasPart']:
                    self.assertEqual(part['@type'],'LearningResource')
                    self.assertIn(escape(part['name']),text)
                    self.assertTrue(part['url'].startswith(doc['url']+'#'))
                    self.assertIn('id="'+part['url'].split('#')[-1]+'"',text)
                self.assertNotIn('offers',doc)

    def test_blank_handoff_in_each_language(self):
        files = set()
        for lang, prefix in enumerate(('/zh', '')):
            for c in CASES:
                text = page(prefix, c)
                f = re.search(r'href="(/assets/briefs/[-a-z0-9]+\.txt)" download', text)
                self.assertIsNotNone(f, c['slug'])
                files.add(f[1])
                brief = (DIST / f[1].lstrip('/')).read_text('utf-8-sig')
                self.assertIn(c['handoff'][lang], brief)
                self.assertIn('/solutions/' + c['slug'], brief)
                self.assertNotIn('__LASTMOD__', brief)
                for row in c['rows']:
                    self.assertIn(row[2][lang], brief)
                self.assertEqual(brief.count('[ ]'), len(c['rows']))
                for ref in c['refs']:
                    self.assertIn(DATA['sources'][ref]['url'], brief)
        self.assertEqual(len(files), len(CASES) * 2)


if __name__ == '__main__':
    unittest.main()
