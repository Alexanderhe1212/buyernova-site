"""Check public aliases, feeds, metadata, cache boundaries and local assets."""
from pathlib import Path
import unittest
from urllib.parse import urlsplit,parse_qs
from email.utils import parsedate_to_datetime
from html import unescape
from xml.etree import ElementTree as ET
import hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'dist'

EXPECTED_ORG_SAME_AS = [
    "https://github.com/Alexanderhe1212/buyer-radar-releases",
    "https://github.com/Alexanderhe1212/open-backlink-kit",
    "https://www.npmjs.com/package/open-backlink-kit",
    "https://chromewebstore.google.com/detail/cjihiidjikglbemcjnkmfgnmgihmkcfo",
    "https://microsoftedge.microsoft.com/addons/detail/oieodonoblikabakfalmghlnjcinohnn",
    "https://doi.org/10.5281/zenodo.25276021",
]


class SiteOutput(unittest.TestCase):
    def setUp(self):
        self.pages=[e.text for e in ET.parse(WEB/'sitemap.xml').iterfind('.//{*}loc')]
        self.assertTrue(self.pages)
        self.host=urlsplit(self.pages[0]).netloc

    def test_feeds_follow_original_publication_and_use_valid_dates(self):
        articles=json.loads((ROOT/'data/articles.json').read_text(encoding='utf-8'))
        by_path={'/docs/'+a['slug']:a for a in articles}
        for prefix,lang in [('', 'en'),('/zh','zh')]:
            root=ET.parse(WEB/(prefix.strip('/')or '.')/'feed.xml').getroot()
            self.assertTrue(root.findtext('channel/language').startswith(lang))
            items=root.findall('channel/item')
            self.assertEqual(len(items),len(articles))
            self.assertEqual(len(set(i.findtext('guid')for i in items)),len(articles))
            last=None
            for item in items:
                link=item.findtext('link')
                self.assertEqual(item.findtext('guid'),link)
                self.assertIn(link,self.pages)
                article=by_path[urlsplit(link).path.removeprefix(prefix)]
                self.assertEqual(item.findtext('title'),article['title'+lang.title()])
                self.assertEqual(item.findtext('description'),article['summary'+lang.title()])
                when=parsedate_to_datetime(item.findtext('pubDate'))
                self.assertIsNotNone(when.utcoffset())
                self.assertEqual(when.date().isoformat(),article['datePublished'])
                if last:self.assertLessEqual(when,last)
                last=when

    def test_cache(self):
        h=(WEB/'_headers').read_text(encoding='utf8')
        for mask in ('/assets/*','/assets/pay-*','/assets/screenshots/*','/api/*',
                     '/pricing','/activate','/zh/pricing','/zh/activate'):
            self.assertIn('\n'+mask+'\n  ! Cache-Control\n  Cache-Control: ',h)
        self.assertIn('/assets/pay-*\n  ! Cache-Control\n  Cache-Control: no-store',h)

    def test_every_asset_reference_and_schema(self):
        items=set()
        for url in self.pages:
            slug=urlsplit(url).path.strip('/')
            f=WEB/(slug+'.html' if slug else 'index.html')
            self.assertEqual(f.read_bytes(),(WEB/slug/'index.html').read_bytes(),slug)
            page=f.read_text(encoding='utf8')
            self.assertIn('rel="canonical" href="'+url+'"',page)
            self.assertIn('href="https://'+self.host+('/zh' if slug=='zh' or slug.startswith('zh/') else '')+'/feed.xml"',page)
            self.assertNotIn('/assets/og-card.svg',page)
            for raw in re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>',page):
                tree=json.loads(raw)
                for node in tree.get('@graph',[tree]):
                    if node.get('@type')=='Organization':
                        self.assertEqual(node.get('sameAs'),EXPECTED_ORG_SAME_AS)
                        self.assertEqual(node['logo']['width'],node['logo']['height'])
                    if node.get('@type') in ('Article','TechArticle') and '/docs/' in url:
                        self.assertTrue(node.get('image'),url)
            refs=re.findall(r'(?:src|href|poster|content)="([^"]+)"',page)
            refs+=re.findall(r'"(?:image|contentUrl|thumbnailUrl|url)"\s*:\s*\[?"(https?://[^"]+/assets/[^"]+)"',page)
            for raw in refs:
                ref=urlsplit(unescape(raw))
                if ref.netloc not in ('',self.host) or not ref.path.startswith('/assets/'):continue
                if raw in items:continue
                items.add(raw)
                asset=WEB/ref.path.lstrip('/')
                self.assertTrue(asset.is_file(),(slug,raw))
                keys=parse_qs(ref.query)
                if ('v' in keys or re.search(r'/assets/(?:favicon\.svg|pay-[\w.-]+|buyernova-demo\.(?:mp4|jpg)|buyernova-demo-poster\.jpg|og-cover\.png)$',ref.path)):
                    self.assertEqual(keys.get('v'),[hashlib.sha256(asset.read_bytes()).hexdigest()[:10]],(slug,raw))
        self.assertGreaterEqual(len(items),20)

    def test_product_links_and_video_schema_target_canonical_walkthrough(self):
        for prefix, home in [('', '/'), ('zh', '/zh')]:
            raw = (WEB/prefix/'index.html').read_text(encoding='utf8')
            product = (WEB/prefix/'products/buyer-radar.html').read_text(encoding='utf8')
            destination = home + '#product-film'
            links = re.findall(r'href="([^"]*#product-film)"', product)
            with self.subTest(home=home, part='links'):
                self.assertEqual(links, [destination, destination])
                self.assertEqual(raw.count('id="product-film"'), 1)
            with self.subTest(home=home, part='structured data'):
                block = re.search(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
                nodes = json.loads(block.group(1))['@graph']
                ids = [v['@id'] for v in nodes if v['@type'] == 'VideoObject']
                self.assertEqual(ids, ['https://' + self.host + destination])

    def test_walkthrough_and_captions_are_the_same_example(self):
        cues=json.loads((ROOT/'data/preview-transcript.json').read_text(encoding='utf8'))
        self.assertEqual(len(cues),10)
        for lang,prefix in [('en',''),('zh','zh')]:
            raw=(WEB/prefix/'index.html').read_text(encoding='utf8')
            video=raw.split('<video id="bnProductFilm"',1)[1].split('</video>',1)[0]
            self.assertNotIn('autoplay',video)
            self.assertIn('preload="none"',video)
            self.assertIn('width="1920" height="1080"',video)
            self.assertEqual(video.count('kind="captions"'),2)
            self.assertEqual(raw.count('data-film-cue='),len(cues))
            self.assertIn('/buyernova-demo-'+lang+'.vtt?v=',video)
            txt=(WEB/'assets'/('buyernova-demo-'+lang+'.vtt')).read_text(encoding='utf8')
            rows=re.findall(r'(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})\n([^\n]+)',txt)
            self.assertEqual(len(rows),len(cues))
            for c,(start,end,label) in zip(cues,rows):
                self.assertEqual(label,c[lang])
                self.assertEqual(start,'00:00:%06.3f'%c['start'])
                self.assertEqual(end,'00:00:%06.3f'%c['end'])
                self.assertIn('data-film-cue="'+str(c['start'])+'"',raw)
                self.assertIn(c[lang],unescape(raw.split('id="bnProductFilm"')[1]))
            self.assertNotIn('xgThXumO9Nk',raw)

    def test_download_urls_follow_the_advertised_build(self):
        config=json.loads((ROOT/'config/brand.json').read_text())['downloads']
        release='/releases/download/v'+config['latestVersion']+'/'
        for prefix in ('','zh'):
            page=(WEB/prefix/'download/index.html').read_text(encoding='utf8')
            for key in ('macosDmgUrl','windowsZipUrl','checksumsUrl'):
                self.assertIn(release+config[key].split('/')[-1],page)
            for key in ('macosSha256','windowsSha256'):
                self.assertIn(config[key],page)
        for page in WEB.rglob('*.html'):
            raw=page.read_text(encoding='utf8')
            self.assertNotIn('/releases/latest/download/',raw,page)
            self.assertNotIn('xgThXumO9Nk',raw,page)

    def test_release_ledger_is_sourced_and_current(self):
        rows=json.loads((ROOT/'data/releases.json').read_text(encoding='utf8'))
        config=json.loads((ROOT/'config/brand.json').read_text())['downloads']
        self.assertEqual(rows[0]['tag'],'v'+config['latestVersion'])
        self.assertEqual(rows[0]['date'],config['releaseDate'])
        self.assertGreaterEqual(len(rows),31)
        self.assertEqual(len(set(row['tag'] for row in rows)),len(rows))
        self.assertEqual(sorted([r['date'] for r in rows],reverse=True),[r['date'] for r in rows])
        for prefix,lang in [('','en'),('zh','zh')]:
            page=unescape((WEB/prefix/'changelog/index.html').read_text(encoding='utf8'))
            self.assertIn('href="/'+(prefix+'/' if prefix else '')+'download"',page)
            for row in rows:
                self.assertRegex(row['tag'],r'^v\d+\.\d+\.\d+$')
                self.assertIn('https://github.com/Alexanderhe1212/buyer-radar-releases/releases/tag/'+row['tag']+'"',page)
                self.assertIn('datetime="'+row['date']+'"',page)
                self.assertGreater(len(row[lang]),10)
                self.assertIn(row[lang],page)
            self.assertNotIn('v4.1–v',page)
            self.assertNotIn('v4.1 到',page)

    def test_identity_points_to_the_verified_desktop_release_channel(self):
        expected='https://github.com/Alexanderhe1212/buyer-radar-releases'
        self.assertEqual(json.loads((ROOT/'config/brand.json').read_text())['buyerRadarRepoUrl'],expected)
        for prefix in ('','zh'):
            for name in ('index','pricing','products','products/buyer-radar','download'):
                text=(WEB/prefix/(name+'.html')).read_text()
                nodes=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',text,re.S)[1])['@graph']
                desktop=[n for n in nodes if n.get('@type')=='SoftwareApplication'and n.get('name')=='BuyerNova']
                self.assertEqual(len(desktop),1)
                self.assertEqual(desktop[0].get('sameAs'),[expected])
                for n in nodes:
                    if n['@type']=='Organization':self.assertEqual(n.get('sameAs'),EXPECTED_ORG_SAME_AS)

    def test_faq_scopes_and_visible_questions(self):
        for locale in ('','zh'):
            topics = []
            for slug in ('index','pricing'):
                page=(WEB/locale/(slug+'.html')).read_text()
                graph=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',page,re.S)[1])['@graph']
                records=next(x for x in graph if x['@type']=='FAQPage')['mainEntity']
                items=re.findall(r'<details class="faq-item" data-faq-item="([^"]+)"><summary>(.*?)</summary><p>(.*?)</p></details>',page,re.S)
                self.assertGreaterEqual(len(items),6)
                labels=re.findall(r'data-faq-cat="([^"]+)"',page)
                self.assertEqual(set(labels),{'all'}|{t[0] for t in items})
                self.assertEqual(len(set(labels)),len(labels))
                self.assertIn('class="faq-tabs" hidden',page)
                self.assertEqual([(unescape(q),unescape(a)) for cat,q,a in items],
                    [(r['name'],r['acceptedAnswer']['text']) for r in records])
                topics.append(set(r['name'] for r in records))
            self.assertFalse(topics[0] & topics[1])
            product=(WEB/locale/'products.html').read_text()
            self.assertIn('id="task-directory"',product)
            self.assertNotIn('Research tasks for the same target market',product)
            self.assertNotIn('同一目标市场下的研究分工',product)

    def test_tool_evidence_and_comparison_tables(self):
        for locale in ('','zh'):
            for slug in ('open-source','solutions','tools/spf-dmarc-record-generator'):
                page=(WEB/locale/slug/'index.html').read_text(encoding='utf8')
                start=page.split('<table class="bn-decision-table">',1)[-1]
                self.assertNotEqual(start,page,(locale,slug))
                table=start.split('</table>',1)[0]
                self.assertRegex(table,r'<caption id="[^"]+">[^<]+</caption>')
                self.assertEqual(table.count('scope="col"'),3)
                self.assertGreaterEqual(table.count('scope="row"'),3)
                labels=re.findall(r'<th scope="col">([^<]+)</th>',table)
                self.assertEqual(len(labels),3)
                for row in table.split('<tbody>',1)[1].split('</tr>')[:-1]:
                    hints=re.findall(r'<span class="bn-column" aria-hidden="true">([^<]+)</span>',row)
                    self.assertEqual(hints,labels[1:],(slug,locale))
            for slug in ('glossary','tools/ramp-up-calculator','tools/send-time-window-planner'):
                page=(WEB/locale/slug/'index.html').read_text(encoding='utf8')
                self.assertIn('/assets/desktop-defaults-5.1.0.txt',page,(locale,slug))
            note=(WEB/'assets/desktop-defaults-5.1.0.txt').read_text(encoding='utf8')
            for n in (4,5,9,10):
                self.assertIn(str(round(n/150*100,1))+'%',note)
            page=(WEB/locale/'tools/export-quote-fob-cif-calculator/index.html').read_text(encoding='utf8')
            self.assertIn('id="fqInsurance"',page)
            self.assertIn('href="#fqInsurance"',page)
            self.assertIn('49.50',page)

    def test_illustrations_match_page_social_and_article(self):
        examples=json.loads((ROOT/'data/guide_examples.json').read_text(encoding='utf8'))
        available={a['slug'] for a in json.loads((ROOT/'data/articles.json').read_text(encoding='utf8'))}
        self.assertGreaterEqual(len(examples),43)
        self.assertTrue(set(examples)<=available)
        files=set()
        for slug,entry in examples.items():
            self.assertIn(entry['kind'],('file','bar','calc'))
            if entry['kind']=='bar':
                self.assertEqual(len(entry['bars']),2)
                self.assertTrue(min(entry['bars'])>=0 and max(entry['bars'])>0)
            for prefix,language in (('','en'),('zh','zh')):
                page=(WEB/prefix/'docs'/slug/'index.html').read_text(encoding='utf8')
                sample=entry[language]
                self.assertEqual(len(sample['rows']),3)
                name=slug+'-'+language+'.jpg'
                f=WEB/'assets/guides'/name
                self.assertLess(f.stat().st_size,180000,name)
                self.assertEqual(f.read_bytes()[:2],b'\xff\xd8')
                path='/assets/guides/'+name+'?v='+hashlib.sha256(f.read_bytes()).hexdigest()[:10]
                uri='https://'+self.host+path
                files.add(name)
                for marker in ('property="og:image"','name="twitter:image"'):
                    self.assertIn(marker+' content="'+uri+'"',page[:page.index('</head>')],name)
                self.assertTrue('property="og:image:alt"' in page and 'name="twitter:image:alt"' in page)
                nodes=[node for graph in re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>',page)
                       for node in json.loads(graph).get('@graph',[]) if node.get('@type') in ('Article','TechArticle')]
                self.assertEqual([n['image'] for n in nodes],[uri])
                self.assertIn('src="'+path+'"',page,name)
                self.assertIn(sample['note'],unescape(page),name)
        self.assertEqual(files,{p.name for p in (WEB/'assets/guides').glob('*.jpg')})

if __name__=='__main__':unittest.main()
