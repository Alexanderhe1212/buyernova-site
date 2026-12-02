// Returns the canonical https://buyernova.com URL for requests that arrive on a duplicate host
// (www.buyernova.com or the production buyernova.pages.dev alias), or null if no redirect is needed.
// Per-deployment preview hosts such as 4c90b26a.buyernova.pages.dev are left alone for testing.
const CANONICAL_HOST = 'buyernova.com';
const DUPLICATE_HOSTS = new Set(['www.buyernova.com', 'buyernova.pages.dev']);

export function canonicalRedirect(urlString) {
  const url = new URL(urlString);
  if (!DUPLICATE_HOSTS.has(url.hostname.toLowerCase())) return null;
  url.protocol = 'https:';
  url.hostname = CANONICAL_HOST;
  url.port = '';
  return url.toString();
}
