import { h, icon } from "./dom.js";

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function tokenize(value, indent = 0) {
  const pad = "  ".repeat(indent);
  if (value === null) return `<span class="json-null">null</span>`;
  const t = typeof value;
  if (t === "boolean") return `<span class="json-bool">${value}</span>`;
  if (t === "number") return `<span class="json-number">${value}</span>`;
  if (t === "string")
    return `<span class="json-string">"${escapeHtml(value)}"</span>`;
  if (Array.isArray(value)) {
    if (value.length === 0) return `<span class="json-punc">[]</span>`;
    const inner = value
      .map((v) => `${pad}  ${tokenize(v, indent + 1)}`)
      .join(`<span class="json-punc">,</span>\n`);
    return `<span class="json-punc">[</span>\n${inner}\n${pad}<span class="json-punc">]</span>`;
  }
  if (t === "object") {
    const keys = Object.keys(value);
    if (keys.length === 0) return `<span class="json-punc">{}</span>`;
    const inner = keys
      .map((k) => {
        return `${pad}  <span class="json-key">"${escapeHtml(k)}"</span><span class="json-punc">:</span> ${tokenize(value[k], indent + 1)}`;
      })
      .join(`<span class="json-punc">,</span>\n`);
    return `<span class="json-punc">{</span>\n${inner}\n${pad}<span class="json-punc">}</span>`;
  }
  return escapeHtml(String(value));
}

export function jsonViewer(value, { downloadName } = {}) {
  const text = value == null ? "null" : JSON.stringify(value, null, 2);
  const pre = h("pre", { class: "json-viewer", html: tokenize(value) });

  const toolbar = h("div", { class: "row", style: { justifyContent: "flex-end", gap: "6px" } }, [
    h("button", {
      class: "btn btn-ghost btn-sm",
      title: "Copy JSON",
      html: `${icon("copy", 14)}<span style="margin-left:6px">Copy</span>`,
      onClick: async () => {
        try {
          await navigator.clipboard.writeText(text);
          toolbar.querySelector("button").textContent = "Copied";
          setTimeout(() => {
            toolbar.querySelector("button").innerHTML = `${icon("copy", 14)}<span style="margin-left:6px">Copy</span>`;
          }, 1500);
        } catch {}
      },
    }),
    downloadName &&
      h("button", {
        class: "btn btn-ghost btn-sm",
        title: "Download JSON",
        html: `${icon("download", 14)}<span style="margin-left:6px">Download</span>`,
        onClick: () => {
          const blob = new Blob([text], { type: "application/json" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = downloadName;
          a.click();
          URL.revokeObjectURL(url);
        },
      }),
  ]);

  return h("div", { class: "stack" }, [toolbar, pre]);
}
