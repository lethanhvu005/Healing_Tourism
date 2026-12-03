import type { Plugin } from 'vite';
import { readFile } from 'node:fs/promises';

type Metadata = { title: string; description: string; canonical: string; image: string; heroImage?: string; robots: string; status: number; schema: unknown };
const escape = (value: string) => value.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!));

// HTML crawlers and link previews receive DB metadata without running React.
export function seoPlugin(apiOrigin: string): Plugin {
  async function enrich(html: string, path: string) {
    const response = await fetch(`${apiOrigin}/api/v1/catalog/metadata/?path=${encodeURIComponent(path)}`, { signal: AbortSignal.timeout(3000) });
    if (!response.ok) throw new Error('Metadata API unavailable');
    const data = await response.json() as Metadata;
    const head = `<title>${escape(data.title)}</title><meta name="description" content="${escape(data.description)}"><meta name="robots" content="${data.robots}"><link rel="canonical" href="${escape(data.canonical)}"><meta property="og:title" content="${escape(data.title)}"><meta property="og:description" content="${escape(data.description)}"><meta property="og:url" content="${escape(data.canonical)}"><meta property="og:type" content="website">${data.image ? `<meta property="og:image" content="${escape(data.image)}">` : ''}${data.schema ? `<script id="catalog-structured-data" type="application/ld+json">${JSON.stringify(data.schema).replace(/</g, '\\u003c')}</script>` : ''}`;
    const hero = data.heroImage && /^\/(?:api\/v1\/catalog\/images\/|assets\/)/.test(data.heroImage)
      ? `<link rel="preload" as="image" fetchpriority="high" data-home-hero href="${escape(data.heroImage)}">` : '';
    const catalog = path === '/' ? '<link rel="preload" as="fetch" crossorigin="use-credentials" href="/api/v1/catalog/tours/?pageSize=6"><link rel="preload" as="fetch" crossorigin="use-credentials" href="/api/v1/catalog/activities/?pageSize=50&amp;page=1">' : '';
    return { html: html.replace(/<title>[\s\S]*?<\/title>/i, '').replace(/<meta name="(?:description|robots)"[^>]*>/g, '').replace('</head>', `${head}${catalog}${hero}</head>`), data };
  }
  return {
    name: 'catalog-db-metadata',
    transformIndexHtml: {
      order: 'pre',
      async handler(html, context) {
        if (!context.server) return html; // Build must not require a running API.
        try { return (await enrich(html, context.path)).html; } catch { return html; }
      },
    },
    configurePreviewServer(server) {
      server.middlewares.use(async (request, response, next) => {
        const path = new URL(request.url || '/', 'http://localhost').pathname;
        if (request.method !== 'GET' || /\.[^/]+$/.test(path) || /^\/(api|admin|static)\//.test(path) || !request.headers.accept?.includes('text/html')) return next();
        try {
          const html = await readFile(new URL('./dist/index.html', import.meta.url), 'utf8');
          const result = await enrich(html, path);
          for (const [key, value] of Object.entries(server.config.preview.headers || {})) {
            if (value !== undefined) response.setHeader(key, value);
          }
          response.setHeader('Content-Type', 'text/html; charset=utf-8');
          response.setHeader('X-Robots-Tag', result.data.robots);
          response.setHeader('Cache-Control', 'no-store');
          response.statusCode = result.data.status;
          response.end(result.html);
        } catch {
          // Fail closed for indexing when the DB/API is unavailable, but keep the UI retry flow available.
          response.setHeader('X-Robots-Tag', 'noindex,nofollow'); next();
        }
      });
    },
  };
}
