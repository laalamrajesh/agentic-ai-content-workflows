/**
 * Tiny subscribable store. Same shape as a future Zustand/Redux selector hook,
 * so a React port can replace `store.subscribe(fn)` with `useStore(selector)`.
 */

const listeners = new Set();
let state = {
  currentTenantId: "acme",
  modal: null,
};

export function getState() {
  return state;
}

export function setState(patch) {
  state = { ...state, ...patch };
  listeners.forEach((fn) => fn(state));
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
