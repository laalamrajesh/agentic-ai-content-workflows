/**
 * Tiny DOM helpers. The shape mirrors hyperscript-style React.createElement so
 * a port to JSX is mechanical.
 */

export function h(tag, attrs = {}, children = []) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class" || k === "className") {
      el.className = v;
    } else if (k === "style" && typeof v === "object") {
      Object.assign(el.style, v);
    } else if (k.startsWith("on") && typeof v === "function") {
      el.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (k === "html") {
      el.innerHTML = v;
    } else if (k === "dataset" && typeof v === "object") {
      Object.assign(el.dataset, v);
    } else if (k in el && typeof v !== "object") {
      try {
        el[k] = v;
      } catch {
        el.setAttribute(k, v);
      }
    } else {
      el.setAttribute(k, v);
    }
  }
  for (const c of [].concat(children)) {
    if (c == null || c === false) continue;
    el.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

export function mount(parent, ...children) {
  while (parent.firstChild) parent.removeChild(parent.firstChild);
  for (const c of children) {
    if (c == null) continue;
    parent.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
  }
}

export function shortId(id, n = 8) {
  if (!id) return "—";
  return id.length > n ? id.slice(0, n) : id;
}

export function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  const now = new Date();
  const diffMs = now - d;
  const sec = Math.floor(diffMs / 1000);
  if (sec < 60) return `${sec}s ago`;
  const min = Math.floor(sec / 60);
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  const day = Math.floor(hr / 24);
  if (day < 30) return `${day}d ago`;
  return d.toLocaleDateString();
}

export function fmtCost(usd) {
  if (typeof usd !== "number") return "—";
  return `$${usd.toFixed(2)}`;
}

export function icon(name, size = 18) {
  // tiny inline SVG set, premium minimal style.
  const paths = {
    tenants:
      '<path d="M3 21h18M5 21V8l7-5 7 5v13M9 21v-6h6v6" />',
    workflows:
      '<path d="M4 6h6v6H4zM14 12h6v6h-6zM10 9h4M16 12V9M10 15h4M14 18H8" />',
    executions:
      '<path d="M4 6h16M4 12h10M4 18h16" /><circle cx="18" cy="12" r="2" />',
    plus: '<path d="M12 5v14M5 12h14" />',
    chevron: '<path d="M9 6l6 6-6 6" />',
    chevronRight: '<path d="M9 6l6 6-6 6" />',
    chevronDown: '<path d="M6 9l6 6 6-6" />',
    play: '<path d="M8 5v14l11-7z" />',
    sparkles:
      '<path d="M12 3l2 5 5 2-5 2-2 5-2-5-5-2 5-2zM19 14l1 2 2 1-2 1-1 2-1-2-2-1 2-1z" />',
    copy: '<rect x="9" y="9" width="11" height="11" rx="2" /><rect x="4" y="4" width="11" height="11" rx="2" />',
    download:
      '<path d="M12 3v12M7 10l5 5 5-5M5 21h14" />',
    close: '<path d="M6 6l12 12M18 6L6 18" />',
    check: '<path d="M5 12l5 5L20 7" />',
    x: '<path d="M6 6l12 12M18 6L6 18" />',
    file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM14 3v6h6" />',
    bolt: '<path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" />',
    bot: '<rect x="4" y="7" width="16" height="13" rx="3" /><path d="M9 14h.01M15 14h.01M12 3v4M8 21h8" />',
    table: '<path d="M3 6h18M3 12h18M3 18h18M9 6v12M15 6v12" />',
    refresh:
      '<path d="M3 12a9 9 0 1 0 3-6.7M3 4v5h5" />',
    user: '<circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" />',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6" />',
    new: '<path d="M9 18l6-6-6-6" />',
  };
  const p = paths[name] || paths.plus;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
}
