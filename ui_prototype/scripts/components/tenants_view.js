import { h, mount, formatDate, icon } from "./dom.js";
import { listTenants } from "../mock_api.js";
import { navigate } from "../router.js";

export async function renderTenants(el) {
  const tenants = await listTenants();

  const head = h("div", { class: "section-head" }, [
    h("div", {}, [
      h("h1", {}, ["Tenants"]),
      h("p", { class: "sub" }, [
        "Each tenant is a fully isolated workspace. Pick one to drill into its workflows and executions.",
      ]),
    ]),
    h("div", { class: "row" }, [
      h("span", { class: "chip chip-mono" }, [`${tenants.length} tenants`]),
    ]),
  ]);

  const grid = h(
    "div",
    { class: "tenants-grid" },
    tenants.map((t) =>
      h(
        "div",
        {
          class: "card interactive tenant-card",
          onClick: () => navigate(`/tenants/${t.id}/workflows`),
        },
        [
          h("div", { class: "tenant-card-head" }, [
            h("div", { class: "tenant-card-avatar" }, [
              t.id.slice(0, 1).toUpperCase(),
            ]),
            h("div", { style: { minWidth: 0 } }, [
              h(
                "div",
                { style: { fontWeight: 600, fontSize: "15px" } },
                [t.name],
              ),
              h("div", { class: "chip chip-mono", style: { marginTop: "4px" } }, [
                t.id,
              ]),
            ]),
          ]),
          h("p", { class: "muted" }, [t.description]),
          h("div", { class: "tenant-card-stats" }, [
            h("div", { class: "tenant-card-stat" }, [
              h("strong", {}, [String(t.workflowCount)]),
              " workflows",
            ]),
            h("div", { class: "tenant-card-stat" }, [
              h("strong", {}, [String(t.executionCount)]),
              " executions",
            ]),
            h("div", { class: "tenant-card-stat" }, [
              "Created ",
              h("strong", {}, [formatDate(t.createdAt)]),
            ]),
          ]),
        ],
      ),
    ),
  );

  mount(el, head, grid);
}
