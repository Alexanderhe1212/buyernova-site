// Keep search parameters when normalizing duplicate hosts or public page aliases.
import { canonicalRedirect } from '../lib/canonical-host.js';

export async function onRequest(context) {
  const target = canonicalRedirect(context.request.url, context.request.method);
  if (target) return Response.redirect(target, 301);
  return context.next();
}
