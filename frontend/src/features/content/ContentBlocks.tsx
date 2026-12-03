import type { Block } from './api';
import './content.css';

function href(value = '') { return (value.startsWith('/') && !value.startsWith('//') && !value.includes('\\')) || /^https:\/\//i.test(value) ? value : undefined; }
export function ContentBlocks({ blocks }: { blocks: Block[] }) {
  return <div className="cms-body">{blocks.map((b, i) => b.type === 'heading' ? <h2 key={i}>{b.text}</h2> : b.type === 'quote' ? <blockquote key={i}>{b.text}</blockquote> : b.type === 'bullet' ? <ul key={i}><li>{b.text}</li></ul> : b.type === 'link' ? <p key={i}><a href={href(b.url)} rel="noopener noreferrer">{b.text}</a></p> : <p key={i}>{b.text}</p>)}</div>;
}
