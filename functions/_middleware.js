// 301 duplicate hosts (www, buyernova.pages.dev) to https://buyernova.com, keeping path and query.
import { canonicalRedirect } from '../lib/canonical-host.js';

export async function onRequest(context) {
  const target = canonicalRedirect(context.request.url);
  if (target) return Response.redirect(target, 301);
  return context.next();
}
