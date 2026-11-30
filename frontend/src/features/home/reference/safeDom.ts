import referenceMarkup from './reference.html?raw';

/** Images follow the same-origin CSP; no data/blob/script URLs or remote trackers. */
export function safeImageUrl(value: unknown): string {
  if (typeof value !== 'string' || !value.trim()) return '';
  try {
    const url = new URL(value, location.origin);
    return ['http:', 'https:'].includes(url.protocol) && url.origin === location.origin
      && !url.username && !url.password ? url.href : '';
  } catch { return ''; }
}

const forbidden = 'script,style,iframe,object,embed,link,meta,base,foreignObject,animate,set';
const marker = /__HT_BIND_(\d+)__/g;
type Value = string | number | null | undefined | Node | Value[];
const templates = new WeakMap<TemplateStringsArray, DocumentFragment>();

export function setImageSource(image: HTMLImageElement, value: unknown) {
  const url = safeImageUrl(value);
  if (url) image.src = url;
  else image.removeAttribute('src');
}

function setAttribute(element: Element, name: string, value: string) {
  if (/^on/i.test(name) || /^(srcdoc|srcset|formaction|action|xlink:href)$/i.test(name)) {
    element.removeAttribute(name);
    return;
  }
  if (name === 'src' || name === 'href') {
    const safe = name === 'href' && value.startsWith('#') ? value : safeImageUrl(value);
    if (!safe) { element.removeAttribute(name); return; }
    value = safe;
  }
  if (name === 'style' && /url\s*\(|expression\s*\(|@import|\\/i.test(value)) {
    element.removeAttribute(name);
    return;
  }
  element.setAttribute(name, value);
}

// Only checked-in markup / literal template segments enter the parser. API values never do.
function parseStatic(source: string): DocumentFragment {
  const parsed = new DOMParser().parseFromString(source, 'text/html');
  parsed.querySelectorAll(forbidden).forEach(node => node.remove());
  const fragment = document.createDocumentFragment();
  fragment.append(...Array.from(parsed.body.childNodes, node => document.importNode(node, true)));
  return fragment;
}

function appendValue(parent: DocumentFragment, value: Value): void {
  if (Array.isArray(value)) value.forEach(item => appendValue(parent, item));
  else if (value instanceof Node) parent.append(value);
  else parent.append(document.createTextNode(String(value ?? '')));
}

/** Tagged DOM template: interpolate text/attributes/nodes, never HTML strings. */
export function dom(strings: TemplateStringsArray, ...values: Value[]): DocumentFragment {
  if (!templates.has(strings)) {
    templates.set(strings, parseStatic(strings.reduce((out, part, i) => out + (i ? `__HT_BIND_${i - 1}__` : '') + part, '')));
  }
  const fragment = templates.get(strings)!.cloneNode(true) as DocumentFragment;
  for (const element of fragment.querySelectorAll('*')) {
    for (const attr of Array.from(element.attributes)) {
      const value = attr.value.replace(marker, (_, index: string) => {
        const bound = values[Number(index)];
        if (bound instanceof Node || Array.isArray(bound)) throw new Error('DOM nodes cannot be attributes');
        return String(bound ?? '');
      });
      setAttribute(element, attr.name, value);
    }
  }
  const walker = document.createTreeWalker(fragment, NodeFilter.SHOW_TEXT);
  const texts: Text[] = [];
  while (walker.nextNode()) texts.push(walker.currentNode as Text);
  for (const node of texts) {
    const source = node.data;
    const replacement = document.createDocumentFragment();
    let offset = 0;
    for (const match of source.matchAll(marker)) {
      replacement.append(document.createTextNode(source.slice(offset, match.index)));
      appendValue(replacement, values[Number(match[1])]);
      offset = match.index! + match[0].length;
    }
    replacement.append(document.createTextNode(source.slice(offset)));
    node.replaceWith(replacement);
  }
  return fragment;
}

/** Private static shell boundary. No caller-supplied markup or rich HTML support. */
export function mountReferenceShell(root: ShadowRoot, styles: string) {
  const shell = parseStatic(referenceMarkup);
  for (const element of shell.querySelectorAll('*')) {
    for (const attr of Array.from(element.attributes)) setAttribute(element, attr.name, attr.value);
  }
  const style = document.createElement('style');
  style.textContent = styles;
  root.replaceChildren(style, shell);
}
