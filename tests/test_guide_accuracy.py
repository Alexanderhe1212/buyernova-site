"""Release copy must tell the same story in the record, page and export."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
CONTENT = json.loads((ROOT / "data/articles.json").read_text(encoding="utf8"))
OBSOLETE = re.compile(r"(?:\bday\s*|第\s*)3[\D]{1,15}7[\D]{1,18}14|3\s*/\s*7\s*/\s*14", re.I)


class GuideAccuracyTest(unittest.TestCase):
    def test_old_schedule_gone(self):
        for row in CONTENT:
            for col, val in row.items():
                if isinstance(val,str):
                    self.assertIsNone(OBSOLETE.search(val), (row["slug"], col))
        self.assertIsNone(OBSOLETE.search((ROOT / "build.py").read_text(encoding="utf8")))

    def test_reviewed_copy(self):
        guides = [row for row in CONTENT if row.get("verifiedRelease") == "5.1.0"]
        self.assertGreaterEqual(len(guides), 7)
        for row in guides:
            for prefix, lang in (("", "En"), ("zh/", "Zh")):
                path = ROOT / "dist" / prefix / "docs" / row["slug"]
                html = path.with_suffix(".html").read_text(encoding="utf8")
                self.assertEqual(html,(path / "index.html").read_text(encoding="utf8"))
                self.assertNotRegex(html, r"100% Local-First Privacy|100% 本地 SQLite 隐私|100% local-first privacy")
                self.assertIn('BN-F-0057', html)
                self.assertIn('BN-F-0060', html)
                self.assertIn(row["dateModified"],html)
                self.assertEqual(html.count("<h1"),1)
                visible = re.sub(r'<(?:script|style).*?</(?:script|style)>|<!--.*?-->', "", html, flags=re.S)
                self.assertNotRegex(visible, r'(?:BN|MTT)-F-\d{3,}')
                self.assertNotRegex(visible, r'(?i)(?:guarantee(?:s|d)? (?:delivery|inbox)|保证送达|精准送达)')
                self.assertIn("send-time-window-planner", visible)
                self.assertIn("4 days" if not prefix else "4 天", visible)
                self.assertIn("10 days" if not prefix else "10 天", visible)
        for prefix in ("", "zh/"):
            page = (ROOT / "dist" / prefix / "docs.html").read_text(encoding="utf8")
            for row in CONTENT:
                self.assertIn('href="/'+prefix+'docs/'+row["slug"]+'"',page)


if __name__=="__main__":
    unittest.main()
