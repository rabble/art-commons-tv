/**
 * Art Commons TV Cloudflare Worker
 *
 * - media.artcommonstv.rabblelabs.com       -> Direct R2 Public Custom Domain for /art/* & /catalog/* (CORS configured on bucket)
 * - media.artcommonstv.rabblelabs.com/api/* -> Worker route for D1-backed catalog API (manifest, feed pages, artwork lookup)
 * - artcommonstv.rabblelabs.com             -> Live Art Commons TV web gallery, /api/*, & bilingual privacy policy
 */

import { CORS_HEADERS, handleApiRequest } from './api.js';
import { handlePairRequest } from './pair.js';

const MEDIA_HOSTS = new Set([
  'media.artcommonstv.rabblelabs.com',
]);

function edgeCache(request) {
  if (request.method !== 'GET' || typeof caches === 'undefined' || !caches.default) return null;
  return caches.default;
}

/** Serve from the colo's Cache API when possible; store cacheable 200s for later requests. */
async function withEdgeCache(request, ctx, produce) {
  const cache = edgeCache(request);
  if (cache) {
    const hit = await cache.match(request);
    if (hit) return hit;
  }
  const response = await produce();
  const cacheControl = response.headers.get('Cache-Control') || '';
  if (cache && response.status === 200 && cacheControl.startsWith('public') && ctx && ctx.waitUntil) {
    ctx.waitUntil(cache.put(request, response.clone()));
  }
  return response;
}

function cacheControlForKey(key) {
  if (key.startsWith('art/')) {
    return 'public, max-age=31536000, immutable';
  }
  if (key.startsWith('catalog/')) {
    return 'public, max-age=300';
  }
  return 'public, max-age=3600';
}

function contentTypeForKey(key) {
  if (key.endsWith('.webp')) return 'image/webp';
  if (key.endsWith('.json')) return 'application/json; charset=utf-8';
  if (key.endsWith('.html')) return 'text/html; charset=utf-8';
  if (key.endsWith('.png')) return 'image/png';
  if (key.endsWith('.jpg') || key.endsWith('.jpeg')) return 'image/jpeg';
  return 'application/octet-stream';
}

async function handleMediaRequest(request, env, url) {
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response('Method Not Allowed', { status: 405, headers: CORS_HEADERS });
  }

  let key = decodeURIComponent(url.pathname).replace(/^\/+/, '');
  if (!key) {
    key = 'catalog/manifest.json';
  }
  if (key.includes('..') || (!key.startsWith('art/') && !key.startsWith('catalog/'))) {
    return new Response('Not Found', { status: 404, headers: CORS_HEADERS });
  }

  const object =
    request.method === 'HEAD'
      ? await env.MEDIA_BUCKET.head(key)
      : await env.MEDIA_BUCKET.get(key);

  if (!object) {
    return new Response('Not Found', { status: 404, headers: CORS_HEADERS });
  }

  const headers = new Headers(CORS_HEADERS);
  object.writeHttpMetadata(headers);
  if (!headers.has('Content-Type')) {
    headers.set('Content-Type', contentTypeForKey(key));
  }
  headers.set('Cache-Control', cacheControlForKey(key));
  if (object.httpEtag) {
    headers.set('ETag', object.httpEtag);
  }

  const ifNoneMatch = request.headers.get('If-None-Match');
  if (ifNoneMatch && object.httpEtag && ifNoneMatch === object.httpEtag) {
    return new Response(null, { status: 304, headers });
  }

  return new Response(request.method === 'HEAD' ? null : object.body, {
    status: 200,
    headers,
  });
}

async function fetchHtmlAsset(request, env, assetPath) {
  const assetUrl = new URL(request.url);
  assetUrl.pathname = assetPath;
  const init = { method: request.method, headers: request.headers };
  const res = await env.ASSETS.fetch(new Request(assetUrl.toString(), init));
  // Cloudflare Workers Assets with auto-trailing-slash may 307/308 `/foo.html` -> `/foo`.
  // Follow that single internal redirect against env.ASSETS so clean URLs never redirect-loop.
  if (res.status >= 300 && res.status < 400) {
    const location = res.headers.get('Location');
    if (location) {
      const redirectedUrl = new URL(location, assetUrl);
      if (redirectedUrl.pathname !== assetUrl.pathname) {
        return env.ASSETS.fetch(new Request(redirectedUrl.toString(), init));
      }
    }
  }
  return res;
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    // /api/pair/* is live ephemeral state and MUST bypass edge caching.
    if (url.pathname === '/api/pair' || url.pathname.startsWith('/api/pair/')) {
      return handlePairRequest(request, env, url);
    }
    // /api/* must be routed before the media-host branch, which 404s keys outside art/ and catalog/.
    if (url.pathname === '/api' || url.pathname.startsWith('/api/')) {
      return withEdgeCache(request, ctx, () => handleApiRequest(request, env, url));
    }
    if (MEDIA_HOSTS.has(url.hostname) || url.pathname.startsWith('/art/') || url.pathname.startsWith('/catalog/')) {
      return withEdgeCache(request, ctx, () => handleMediaRequest(request, env, url));
    }
    if (url.pathname === '/app') {
      url.pathname = '/app/';
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname === '/explore' || url.pathname === '/explore/') {
      return fetchHtmlAsset(request, env, '/explore.html');
    }
    if (url.pathname === '/remote' || url.pathname === '/remote/') {
      return fetchHtmlAsset(request, env, '/remote.html');
    }
    if (url.pathname === '/work' || url.pathname === '/work/' || url.pathname.startsWith('/work/')) {
      return fetchHtmlAsset(request, env, '/work.html');
    }
    return env.ASSETS.fetch(request);
  },
};
