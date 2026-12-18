import { useState } from 'react';

// Small, safe Markdown renderer: headings, paragraphs, lists, quotes, bold, italic, code, links. No raw HTML.
function inline(text, key) {
  const out = []; const re = /(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))|(\*\*([^*]+)\*\*)|(`([^`]+)`)|(\*([^*]+)\*)|(_([^_]+)_)/g;
  let last = 0, m, i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const k = key + '-' + (i++);
    if (m[1]) out.push(<a key={k} href={m[3]} target="_blank" rel="noopener noreferrer">{m[2]}</a>);
    else if (m[4]) out.push(<strong key={k}>{inline(m[5], k)}</strong>);
    else if (m[6]) out.push(<code key={k}>{m[7]}</code>);
    else if (m[8]) out.push(<em key={k}>{m[9]}</em>);
    else if (m[10]) out.push(<em key={k}>{m[11]}</em>);
    last = re.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function blocks(md) {
  const lines = String(md || '').replace(/\r/g, '').split('\n'); const out = []; let i = 0, n = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    const h = line.match(/^(#{1,6})\s+(.*)$/);
    if (h) { const lvl = Math.min(h[1].length, 3); const T = 'h' + (lvl + 1); out.push(<T key={n++} className={'dd-h' + lvl}>{inline(h[2], 'h' + n)}</T>); i++; continue; }
    if (/^\s*([-*+]|\d+[.)])\s+/.test(line)) {
      const ordered = /^\s*\d+[.)]/.test(line); const items = [];
      while (i < lines.length && /^\s*([-*+]|\d+[.)])\s+/.test(lines[i])) { items.push(lines[i].replace(/^\s*([-*+]|\d+[.)])\s+/, '')); i++; }
      const L = ordered ? 'ol' : 'ul';
      out.push(<L key={n++}>{items.map((t, j) => <li key={j}>{inline(t, 'l' + n + j)}</li>)}</L>); continue;
    }
    if (/^>\s?/.test(line)) {
      const q = []; while (i < lines.length && /^>\s?/.test(lines[i])) { q.push(lines[i].replace(/^>\s?/, '')); i++; }
      out.push(<blockquote key={n++}>{inline(q.join(' '), 'q' + n)}</blockquote>); continue;
    }
    if (/^(-{3,}|\*{3,})$/.test(line.trim())) { out.push(<hr key={n++} />); i++; continue; }
    const p = []; while (i < lines.length && lines[i].trim() && !/^(#{1,6}\s|>|\s*([-*+]|\d+[.)])\s+)/.test(lines[i])) { p.push(lines[i]); i++; }
    out.push(<p key={n++}>{inline(p.join(' '), 'p' + n)}</p>);
  }
  return out;
}

export default function DecisionDoc() {
  const [copied, setCopied] = useState(false);
  const memo = props.memo || '';
  const name = 'dialectic-decision.md';
  function save() {
    const head = props.brief ? `> ${props.brief.replace(/\n/g, ' ')}\n\n` : '';
    const url = URL.createObjectURL(new Blob([head + memo + '\n'], { type: 'text/markdown' }));
    const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async function share() {
    try {
      if (navigator.share) { await navigator.share({ title: 'Dialectic decision', text: memo }); return; }
      await navigator.clipboard.writeText(memo); setCopied(true); setTimeout(() => setCopied(false), 1800);
    } catch (e) {}
  }
  return <article className="dd">
    <header className="dd-top">
      <span className="dd-kicker">Decision</span>
      <span className="dd-meta">{props.rounds ? `${props.rounds} ${props.rounds === 1 ? 'round' : 'rounds'} of debate` : ''}</span>
    </header>
    {props.brief && <p className="dd-brief">{props.brief.length > 280 ? props.brief.slice(0, 280) + '…' : props.brief}</p>}
    <div className="dd-body">{blocks(memo)}</div>
    <footer className="dd-actions">
      <button className="dx-ghost" onClick={save}>Save</button>
      <button className="dx-primary" onClick={share}>{copied ? 'Copied' : 'Share →'}</button>
    </footer>
  </article>;
}
