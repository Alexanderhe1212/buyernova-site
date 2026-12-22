"""Bilingual guide facts and public integration boundaries. No network."""
from pathlib import Path
import re
import unittest
import json
import html

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
ARTICLES = json.loads((ROOT / "data/articles.json").read_text(encoding="utf-8"))
MCP = set("""
audit_seo_geo_url generate_seo_geo_fix_pack generate_seo_geo_growth_plan audit_full_site
sync_official_seo_standards find_whitehat_backlinks read_backlink_evidence check_90d_page_lock
""".split())


class IntegrationEvidence(unittest.TestCase):
    def pages(self):
        for zh in (True, False):
            f = DIST / ("zh" if zh else "") / "integrations"
            page = f.with_suffix(".html").read_text(encoding="utf-8")
            self.assertEqual(page, (f / "index.html").read_text(encoding="utf-8"))
            yield zh, page

    def test_existing_anchors_kept_once(self):
        for zh, p in self.pages():
            for item in ("mailbox-compatibility-strip", "int-tencent", "int-netease", "int-outlook",
                         "int-gmail", "int-whatsapp", "mcp-server"):
                self.assertEqual(p.count('id="'+item+'"'), 1, (item, zh))
            self.assertEqual(len(re.findall(r'<h1[\s>]',p)),1)

    def test_gmail_draft_distinct_from_protocol(self):
        for zh, p in self.pages():
            for part in ("gmail.compose", "gmail/api/auth/scopes", "gmail/imap/xoauth2-protocol",
                         "authenticated-client-smtp-submission", "SMTP AUTH", "XOAUTH2", "BN-F-0232"):
                self.assertTrue(part in p,(zh,part))
            self.assertTrue("可管理草稿和发送邮件" in p if zh else "manage drafts and send" in p)
            self.assertTrue("IMAP" in p and "SMTP" in p)

    def test_versioned_mcp_not_store(self):
        for zh, p in self.pages():
            self.assertEqual(set(re.findall(r'<code class="mcp-name">([a-z_0-9]+)</code>',p)),MCP)
            self.assertTrue("3.4.0" in p and "/tree/a7146c7" in p and "BN-F-0234" in p)
            self.assertIn("int-whatsapp",p)
            self.assertTrue("BN-F-0233" in p)
            for bad in ("7-Tool", "7 工具", "v3.2.0", "Verified live integrations", "仅收录已验证上线", "npx -y"):
                self.assertFalse(bad.lower() in p.lower(),(zh,bad))

    def test_integration_description_is_current(self):
        for zh, p in self.pages():
            descriptions = re.findall(r'<meta[^>]*name="description"[^>]*content="([^"]+)"',p)
            self.assertEqual(len(descriptions), 1)
            self.assertTrue('Gmail' in descriptions[0] and 'MCP' in descriptions[0])
            for bad in ("zero cloud","Keychain / DPAPI", "绝不","v5.0.0"):
                self.assertFalse(bad.lower() in p.lower(), (zh,bad))
        copy=(DIST / 'llms-full.txt').read_text()
        self.assertNotRegex(copy, r"Latest Desktop Release\*\*:\s*v5\.0\.0|7-Tool MCP")




class PublicBilling(unittest.TestCase):
    def test_no_unavailable_payment_or_delivery_promise(self):
        patterns = (r"\bpaypal\b", r"3\s*(?:seconds?|秒).{0,35}(?:BNO|BRK1|发码|签发|激活|checkout|pass)",
                    r"within 3 seconds",r"(?:4\.x\s*(?:version )?(?:updates?|更新)|BuyerNova-\*\.(?:dmg|zip))")
        problems = []
        for ext in ('*.html','llms*.txt'):
            for f in DIST.rglob(ext):
                if f.name == 'index.html' and f.parent!=DIST:
                    continue
                page = html.unescape(f.read_text(encoding='utf-8'))
                for regex in patterns:
                    if re.search(regex,page,re.I):problems.append((str(f.relative_to(DIST)),regex[:16]))
        self.assertFalse(problems, (len(problems),problems[:2]))

    def test_checkout_guide_and_binding(self):
        data=json.loads((ROOT / 'config/brand.json').read_bytes())
        self.assertEqual(data["checkout"]["onlineProvider"],"creem")
        slug='buyernova-payment-methods-and-activation'
        for lang in ('zh',''):
            body=(DIST/lang/'docs'/(slug+'.html')).read_text(encoding='utf-8')
            for key in ('BNO','BRK1','BRM','Creem','BN-F-0235','BN-F-0218'):
                self.assertTrue(key in body,(lang,key))
            self.assertTrue(('重复付款' if lang else 'pay again') in body,lang)

    def test_right_files_and_current_tool_counts(self):
        cfg=json.loads((ROOT/'config/brand.json').read_bytes())['downloads']
        files=[cfg[key].split('/')[-1] for key in ('macosDmgUrl','windowsZipUrl')]
        for lang in ('','zh'):
            center=[f for f in (DIST/lang).glob('*.html') if 'Get-FileHash' in f.read_text(encoding='utf-8')]
            self.assertTrue(center)
            for f in center:
                raw=f.read_text(encoding='utf-8')
                for file in files:self.assertTrue(file in raw, (file,f.name))
        obsolete=re.compile(r"7[- ](?:tool[ s]|工具.{0,6}MCP)|MCP.{0,16}7 个工具|7 (?:SEO[/&]GEO )?MCP tools",re.I)
        found=[str(p.relative_to(DIST)) for p in DIST.rglob('*.html') if obsolete.search(p.read_text(encoding='utf-8'))]
        self.assertFalse(found,found[:7])


if __name__ == '__main__':
    unittest.main()
