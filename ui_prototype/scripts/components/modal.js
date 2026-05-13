import { h, icon } from "./dom.js";

let activeBackdrop = null;

export function openModal({ title, body, footer }) {
  closeModal();
  const close = () => closeModal();

  const titleEl =
    typeof title === "string" ? h("span", {}, [title]) : title;

  const modal = h("div", { class: "modal" }, [
    h("div", { class: "modal-header" }, [
      h("div", { class: "modal-title", html: `${icon("file", 16)}` }, [
        h("span", {}, [titleEl]),
      ]),
      h("button", {
        class: "modal-close",
        html: icon("close", 16),
        onClick: close,
      }),
    ]),
    h("div", { class: "modal-body" }, [body]),
    footer && h("div", { class: "modal-footer" }, footer(close)),
  ]);

  const backdrop = h("div", { class: "modal-backdrop", onClick: (e) => {
    if (e.target === backdrop) close();
  } }, [modal]);

  document.getElementById("modal-root").appendChild(backdrop);
  activeBackdrop = backdrop;

  const onKey = (e) => {
    if (e.key === "Escape") close();
  };
  window.addEventListener("keydown", onKey);
  backdrop._onKey = onKey;

  return { close };
}

export function closeModal() {
  if (!activeBackdrop) return;
  if (activeBackdrop._onKey) window.removeEventListener("keydown", activeBackdrop._onKey);
  activeBackdrop.remove();
  activeBackdrop = null;
}
