/**
 * Hash router with pattern matching. Routes look like:
 *   "#/tenants/:tenantId/workflows/:workflowName/executions/:executionId"
 *
 * Each route handler is `(params) => void` and is responsible for painting the view.
 */

const routes = [];
let onChange = null;

export function defineRoute(pattern, handler) {
  routes.push({ pattern, regex: patternToRegex(pattern), keys: patternKeys(pattern), handler });
}

function patternKeys(pattern) {
  return (pattern.match(/:([a-zA-Z_]+)/g) || []).map((k) => k.slice(1));
}

function patternToRegex(pattern) {
  const escaped = pattern
    .replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
    .replace(/:([a-zA-Z_]+)/g, "([^/]+)");
  return new RegExp(`^${escaped}$`);
}

export function navigate(path, { replace = false } = {}) {
  const full = path.startsWith("#") ? path : `#${path}`;
  if (replace) {
    history.replaceState(null, "", full);
    handle();
  } else if (location.hash === full) {
    handle();
  } else {
    location.hash = full;
  }
}

export function currentPath() {
  return location.hash.replace(/^#/, "") || "/";
}

export function onRouteChange(fn) {
  onChange = fn;
}

function handle() {
  const path = currentPath();
  for (const r of routes) {
    const m = path.match(r.regex);
    if (m) {
      const params = {};
      r.keys.forEach((k, i) => (params[k] = decodeURIComponent(m[i + 1])));
      r.handler(params, path);
      if (onChange) onChange(path, params);
      return;
    }
  }
  if (routes.length > 0) {
    routes[0].handler({}, path);
    if (onChange) onChange(path, {});
  }
}

export function startRouter() {
  window.addEventListener("hashchange", handle);
  if (!location.hash) {
    navigate("/tenants", { replace: true });
  } else {
    handle();
  }
}
