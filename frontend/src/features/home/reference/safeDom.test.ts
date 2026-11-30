import { describe, expect, it } from 'vitest';
import { dom, safeImageUrl, mountReferenceShell } from './safeDom';

describe('Home DOM trust boundary', () => {
  it('inserts API HTML as literal text and quoted attributes without creating elements', () => {
    const attack = '\"><img src=x onerror=alert(1)><script>alert(2)</script>&amp;';
    const fragment = dom`<article title="${attack}"><h3>${attack}</h3><p>${attack}</p></article>`;
    expect(fragment.querySelector('h3')!.textContent).toBe(attack);
    expect(fragment.querySelector('p')!.textContent).toBe(attack);
    expect(fragment.firstElementChild!.getAttribute('title')).toBe(attack);
    expect(fragment.querySelector('img,script,[onerror]')).toBeNull();
  });

  it('composes nested DOM nodes without interpreting marker-shaped API text twice', () => {
    const text = '__HT_BIND_0__ <b>literal</b>';
    const child = dom`<span title="${text}">${text}</span>`;
    const fragment = dom`<div>${[child, ' & ', 5]}</div>`;
    expect(fragment.firstElementChild!.textContent).toBe(text + ' & 5');
    expect(fragment.querySelector('span')!.getAttribute('title')).toBe(text);
    expect(fragment.querySelector('b')).toBeNull();
  });

  it.each(['javascript:alert(1)', 'data:image/svg+xml,<svg onload=alert(1)>', 'blob:https://example.test/a', '//evil.test/a.jpg', 'https://evil.test/a.jpg', '', null])('rejects invalid image URL %s', value => {
    expect(safeImageUrl(value)).toBe('');
    expect(dom`<img src="${value}">`.querySelector('img')!.hasAttribute('src')).toBe(false);
  });

  it('preserves query strings in valid same-origin image URLs', () => {
    const path = '/api/v1/catalog/images/abc/?size=large&version=2';
    expect(dom`<img src="${path}">`.querySelector('img')!.src).toBe(location.origin + path);
  });

  it('strips executable markup and unsafe attributes even in a literal template', () => {
    const fragment = dom`<script>alert(1)</script><iframe srcdoc="x"></iframe><img src="javascript:x" onerror="alert(1)"><div style="background:url(javascript:x)"></div>`;
    expect(fragment.querySelector('script,iframe,[onerror],[src],[style]')).toBeNull();
  });

  it('mounts the supplied static design using a separate stylesheet and no executable HTML', () => {
    const root = document.createElement('div').attachShadow({ mode: 'open' });
    mountReferenceShell(root, 'h2 { color: green; }');
    expect(root.querySelector('style')!.textContent).toBe('h2 { color: green; }');
    expect(root.getElementById('destinations')).not.toBeNull();
    expect(root.querySelector('script,iframe,[onclick],[onerror]')).toBeNull();
  });
});
