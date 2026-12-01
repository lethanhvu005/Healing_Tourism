/** Only images from this application are permitted by its CSP. */
export function safeImageUrl(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) return '';
  try {
    const url = new URL(value, location.origin);
    return ['http:', 'https:'].includes(url.protocol) && url.origin === location.origin
      && !url.username && !url.password ? url.href : '';
  } catch { return ''; }
}
