"""Cross-check comparison claims against dated public plan records and built routes."""

import json
import re
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
RECORDS = json.loads((ROOT / "data/comparisons.json").read_text(encoding="utf-8"))
DIMENSIONS = {
    "apollo": ("Apollo", "积分", "calculator"),
    "hunter": ("Hunter", "0.5", "Data Platform"),
    "snov": ("Snov", "5,000", "25,000"),
    "lusha": ("Lusha", "49.90", "400"),
    "zoominfo": ("ZoomInfo", "3,000", "10,000"),
    "instantly": ("Instantly", "1,000", "$47"),
    "smartlead": ("SmartProspect", "$59", "30,000"),
    "lemlist": ("Email", "50,000", "109"),
}


def visible(markup):
    return " ".join(unescape(re.sub(r"<[^>]*>", "", markup)).split())


class ComparisonChecks(unittest.TestCase):
    def pages(self):
        for r in RECORDS:
            for index, code, prefix in [(0, "zh", "zh"), (1, "en", "")]:
                slug = r["slug"].lstrip("/")
                f = DIST / prefix / slug
                body = f.with_suffix(".html").read_text(encoding="utf-8")
                self.assertEqual(body, (f / "index.html").read_text(encoding="utf-8"))
                graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', body, re.S)[1])["@graph"]
                yield r, code, index, prefix, body, {g["@type"]: g for g in graph}

    def test_unique_facts_and_distinct_scenarios(self):
        self.assertEqual(len(RECORDS), len(DIMENSIONS))
        self.assertEqual({r["fact"] for r in RECORDS}, {f"BN-F-{i:04d}" for i in range(238, 246)})
        self.assertEqual({r["slug"].split("/")[-1] for r in RECORDS}, set(DIMENSIONS))
        for key in ("sample", "intro", "example", "figure", "move", "verify", "q1", "q2"):
            for i in range(2):
                self.assertEqual(len({r["copy"][key][i] for r in RECORDS}), 8)

    def test_routes_h1_and_dates(self):
        for r, code, idx, prefix, p, graphs in self.pages():
            route = ("/" + prefix if prefix else "") + r["slug"]
            url = "https://buyernova.com" + route
            self.assertIn(f'<link rel="canonical" href="{url}"', p)
            h1 = visible(r["h1_" + code])
            self.assertEqual([visible(t) for t in re.findall(r"<h1[^>]*>(.*?)</h1>", p, re.S)], [h1])
            self.assertEqual(visible(re.search(r"<title>(.*?)</title>", p)[1]),
                             visible(r["title_" + code].format(bname="BuyerNova")))
            article = graphs["Article"]
            self.assertEqual(article["headline"], h1)
            self.assertEqual(article["mainEntityOfPage"], url)
            self.assertEqual(article["datePublished"][:10], r["published"])
            self.assertGreaterEqual(article["dateModified"][:10], "2026-12-22")
            self.assertEqual(article["description"], r["copy"]["desc"][idx])
            self.assertIn(r["fact"], p)

    def test_official_pricing_limits_and_explicit_examples(self):
        for r, code, idx, prefix, p, graphs in self.pages():
            page = visible(p)
            for url in [r["comp_url"]] + r["sources"]:
                self.assertIn(f'href="{url}"', p)
            for key in ("unit", "cost", "ceiling", "example", "figure", "move", "verify"):
                self.assertIn(r["copy"][key][idx], page)
            for item in DIMENSIONS[r["slug"].split("/")[-1]]:
                if idx == 0 and item == "calculator" or idx == 1 and item == "积分":
                    continue
                self.assertIn(item, page)
            for s in ("5.1.0", "iCloud Drive", "假设" if not idx else "hypothetical",
                      "¥1,280" if not idx else "$199", "¥2,980" if not idx else "$499",
                      "停发" if not idx else "opt-outs", "钥匙串" if not idx else "Keychain"):
                self.assertIn(s, page)
            for bad in ("$1,188+", "$5,000+", "Compliance-safe", "明确推荐", "when you need a hosted cloud contact database", "100% offline", "compliance-safe"):
                self.assertNotIn(bad, page)

    def test_localized_paths_anchors_and_faq_parity(self):
        for r, code, idx, prefix, p, graph in self.pages():
            for anchor in ("migration-workflow", "how-we-compared"):
                self.assertEqual(p.count('id="' + anchor + '"'), 1)
                self.assertIn(f'href="#{anchor}"', p)
            for slug in r["related"]:
                link = ('/' + prefix if prefix else '') + slug
                self.assertIn(f'href="{link}"', p)
                self.assertTrue((DIST / link.lstrip("/") / "index.html").exists(), link)
            faqs = graph["FAQPage"]["mainEntity"]
            self.assertEqual(len(faqs), 3)
            items = re.findall(r'<details class="faq-item"[^>]*>.*?<summary>(.*?)</summary>\s*<p>(.*?)</p>', p, re.S)
            self.assertEqual([(visible(q), visible(a)) for q, a in items],
                             [(q["name"], unescape(q["acceptedAnswer"]["text"])) for q in faqs])

    def test_hub_and_details_agree(self):
        for idx, prefix in enumerate(("zh", "")):
            body = (DIST / prefix / "alternatives/index.html").read_text(encoding="utf-8")
            page = visible(body)
            for r in RECORDS:
                link = ("/" + prefix if prefix else "") + r["slug"]
                self.assertIn(f'href="{link}"', body)
                self.assertIn(f'href="{r["comp_url"]}"', body)
                self.assertIn(r["copy"]["unit"][idx], page)
                self.assertIn(r["copy"]["cost"][idx], page)
            self.assertNotRegex(page, r"\$1,188|\$5,000\+|Local-Only SQLite|纯本机 SQLite|Compliance-Safe")


if __name__ == "__main__":
    unittest.main()
