"""Reject any gallery change until a data-free render has been inspected."""
import hashlib
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
# BuyerNova 5.1.0 UI, mock records with reserved .example addresses.
# Check the entire frame, including dialogs, the background and metadata,
# before updating this allowlist. Never use a live workspace as the source.
REVIEWED = {
    "app-crm.jpg": "e89fd441266240f7d99b09d8efed97fa41530748d4aea13121201193177cd0bd",
    "app-customer.jpg": "2810317660c7bc86394b7034cde3746faf8b8ca548bee9d3537490c9c2c0587b",
    "app-business.jpg": "81314ef0b1b86a295c9910196f3163e4f16780f0f55f0a34535f6e043b5ccbd1",
    "app-deliverability.jpg": "413646aaf8e4599ad960f90b3bef6bc97393f45de089bc79f196fec0af245235",
}


class PublicDemoTest(unittest.TestCase):
    def test_only_reviewed_examples(self):
        for base in ("public", "dist"):
            gallery = ROOT / base / "assets/screenshots"
            self.assertFalse(gallery.is_symlink())
            self.assertEqual(set(x.name for x in gallery.iterdir() if x.name != ".DS_Store"), set(REVIEWED))
            for name, sha in REVIEWED.items():
                with self.subTest(base=base, image=name):
                    path = gallery / name
                    self.assertFalse(path.is_symlink())
                    data = path.read_bytes()
                    self.assertTrue(hashlib.sha256(data).hexdigest() == sha, "Unreviewed gallery image")
                    self.assertTrue(data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"))
                    for marker in (b"Exif\x00", b"XML:com.adobe.xmp", b"http://ns.adobe.com/xap"):
                        self.assertNotIn(marker, data[:1024])

    def test_gallery_can_be_replaced(self):
        headers = (ROOT / "dist/_headers").read_text()
        self.assertIn("/assets/screenshots/*\n  ! Cache-Control\n  Cache-Control: no-store\n", headers)
        self.assertGreater(headers.index("/assets/screenshots/*"), headers.index("/assets/*"))
        for page in ("index.html", "zh/index.html", "zh.html"):
            content = (ROOT / "dist" / page).read_text()
            references = re.findall(r'(?:src|data-stage-src|data-wf-src)="(/assets/screenshots/[^"]+)"', content)
            expected = {f"/assets/screenshots/{name}?v={sha[:10]}" for name, sha in REVIEWED.items()}
            self.assertEqual(len(references), 9)
            self.assertEqual(set(references), expected)


if __name__ == "__main__":
    unittest.main()
