"""Submission scope and receipt attribution. No requests or real state access."""
import unittest
import sys
from pathlib import Path
from io import StringIO
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import submit_search_engines as indexing


class TestReceipts(unittest.TestCase):
    def test_unknown_success_cannot_claim_the_first_url(self):
        self.assertEqual(indexing.confirmed_urls(['a', 'b'], {'success': 1}), [])
        self.assertEqual(indexing.confirmed_urls(['a', 'b'], {'success': 1, 'not_valid': ['a']}), ['b'])
        self.assertEqual(indexing.confirmed_urls(['a', 'b'], {'success': 2}), ['a', 'b'])
        for obj in [None, {}, {'success': True}, {'success': '1'}, {'success': -1},
                    {'success': 1, 'not_same_site': 'b'}, {'success': 3}, {'error': 400, 'success': 2}]:
            self.assertEqual(indexing.confirmed_urls(['a', 'b'], obj), [])

    def test_scope_is_a_subset_of_sitemap(self):
        page = "https://buyernova.com/download"
        self.assertEqual(indexing.restrict_urls({page: 'd', 'https://buyernova.com/': ''}, [page]), {page: 'd'})
        with self.assertRaises(ValueError):
            indexing.restrict_urls({page: 'd'}, ['https://other.example/'])

    def test_preview_does_not_resolve_any_optional_token(self):
        with patch.object(indexing, 'resolve_baidu_token') as resolve, \
                patch.object(indexing, 'load_sitemap', return_value={'https://buyernova.com/': 'v2'}), \
                patch.object(indexing, 'load_state', return_value={'baidu': {}, 'indexnow': {}}), \
                patch.object(indexing.urllib.request, 'urlopen') as network, redirect_stdout(StringIO()):
            indexing.main(['--dry-run', '--indexnow-only'])
            resolve.assert_not_called()
            network.assert_not_called()

    def test_sensitive_endpoint_fails_closed_on_redirect(self):
        with self.assertRaises(indexing.urllib.error.HTTPError):
            indexing.NoRedirect().redirect_request(None, None, 307, 'moved', {}, 'http://example.test')


if __name__ == '__main__':
    unittest.main()
