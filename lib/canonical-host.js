// Only routes with a canonical English/Chinese page in the sitemap acquire
// clean URLs. Do not redirect an unknown path into an unrelated page.
import { publicPaths } from './public-paths.js';
const CANONICAL_HOST = 'buyernova.com';
const DUPLICATE_HOSTS = new Set(['www.buyernova.com', 'buyernova.pages.dev']);

function pagePath(path){
  if (path === '/index.html') return '/';
  if (!/^\/[a-z0-9/-]+(?:\.html)?$/.test(path) || path.includes('//')) return path;
  const candidate = path.replace(/(?:\/index\.html|\.html|\/)$/, '');
  return publicPaths.has(candidate) ? candidate : path;
}

export function canonicalRedirect(urlString, method = 'GET') {
  const url = new URL(urlString);
  const duplicate = DUPLICATE_HOSTS.has(url.hostname);
  if (!duplicate && url.hostname !== CANONICAL_HOST) return null;
  const path = method === 'GET' || method === 'HEAD' ? pagePath(url.pathname) : url.pathname;
  if (!duplicate && path === url.pathname) return null;
  url.protocol = 'https:';
  url.hostname = CANONICAL_HOST;
  url.port = '';
  url.pathname = path;
  return url.toString();
}
