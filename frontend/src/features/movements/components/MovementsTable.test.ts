import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { h } from "vue";
import { createMemoryHistory, createRouter, RouterLink } from "vue-router";

import { BaseTooltipProvider } from "@/shared/components";

import {
  COMPENSATION,
  COST_ADJUSTMENT,
  OUTGOING,
  PRODUCTION_OUTPUT,
  SALE_CONSUMPTION,
  movement,
} from "../fixtures";
import type { Movement } from "../types";
import MovementsTable from "./MovementsTable.vue";

let wrapper: VueWrapper | undefined;

beforeEach(() => {
  setActivePinia(createPinia());
});

afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
});

function mountTable(movements: Movement[]) {
  wrapper = mount({
    render: () =>
      h(BaseTooltipProvider, () => h(MovementsTable, { movements })),
  });
  return wrapper.findAll("tbody tr");
}

describe("MovementsTable", () => {
  it("shows a purchase and an outgoing movement with sign, color and values", () => {
    // Transactions 05 · case 09
    const [purchase, outgoing] = mountTable([movement(), OUTGOING]);

    expect(purchase!.get('[data-part="code"]').text()).toBe("MV-3F2A9C1B");
    expect(purchase!.text()).toMatch(/13\/10\/2026 \d{2}:\d{2}/);
    expect(purchase!.text()).toContain("Entrada");
    expect(purchase!.get('[data-part="quantity"]').text()).toBe("+15 kg");
    expect(purchase!.get('[data-part="quantity"]').classes()).toContain(
      "text-success-text",
    );
    expect(purchase!.get('[data-part="value"]').text()).toBe("R$ 1.500,00");
    expect(purchase!.get('[data-part="unit-cost"]').text()).toBe(
      "R$ 100,00 / kg",
    );
    expect(outgoing!.get('[data-part="quantity"]').text()).toBe("-10 kg");
    expect(outgoing!.get('[data-part="quantity"]').classes()).toContain(
      "text-danger-text",
    );
    expect(outgoing!.get('[data-part="value"]').text()).toBe("R$ 924,04");
  });

  it("shows a cost adjustment without quantity, with the signed difference and the new cost", () => {
    // Transactions 24 · case 4
    const [row] = mountTable([COST_ADJUSTMENT]);

    expect(row!.text()).toContain("Ajuste de custo");
    expect(row!.get('[data-part="quantity"]').text()).toBe("—");
    expect(row!.get('[data-part="quantity"]').classes()).toContain("text-text-muted");
    expect(row!.get('[data-part="value"]').text()).toBe("-R$ 100,00");
    expect(row!.get('[data-part="unit-cost"]').text()).toBe("Novo custo R$ 40,00 / kg");
  });

  it("shows a compensation as a cost adjustment", () => {
    // Transactions 26 · case 8
    const [row] = mountTable([COMPENSATION]);

    expect(row!.text()).toContain("Ajuste de custo");
    expect(row!.get('[data-part="quantity"]').text()).toBe("—");
    expect(row!.get('[data-part="value"]').text()).toBe("+R$ 250,00");
  });

  it('adds "Estornado" to a reversed line', () => {
    // Transactions 05 · case 10
    const [row] = mountTable([
      movement({
        reversed_by: { id: OUTGOING.id, code: "MV-7A1B2C3D" },
        is_reversible: false,
      }),
    ]);

    expect(row!.text()).toContain("Entrada");
    expect(row!.get('[data-part="reversed"]').text()).toBe("Estornado");
  });

  it('shows "—" without a reason and the whole reason in the title', () => {
    // Transactions 05 · case 11
    const long =
      "Requisição da cozinha principal para o turno do jantar de sexta-feira";
    const [empty, full] = mountTable([
      movement({ reason: null }),
      movement({ id: OUTGOING.id, reason: long }),
    ]);

    expect(empty!.get('[data-part="reason"]').text()).toBe("—");
    expect(full!.get('[data-part="reason"]').attributes("title")).toBe(long);
  });

  it("shows the lot of a label reading in place of the empty reason", () => {
    // F13 (2026-12-04): a label line has no order nor posting; the lot says where it came from
    const lot = {
      id: "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
      code: "OP-2026-231",
      expires_at: "2026-12-10",
    };
    const [reading, withReason] = mountTable([
      movement({
        movement_type: "label_use",
        reason: null,
        lots: [{ lot, quantity: "-500.000" }],
      }),
      movement({
        id: OUTGOING.id,
        movement_type: "label_use",
        reason: "Pote aberto",
        lots: [{ lot, quantity: "-500.000" }],
      }),
    ]);

    expect(reading!.get('[data-part="lot"]').text()).toBe("Lote OP-2026-231");
    expect(reading!.find('[data-part="reason"]').exists()).toBe(false);
    expect(withReason!.get('[data-part="reason"]').text()).toBe("Pote aberto");
  });

  it("links a line of a production order to its order and never offers the reversal", async () => {
    // Transactions 12 · case 04
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/", component: { render: () => null } },
        {
          path: "/producao/:orderId",
          name: "producao-ordem",
          component: { render: () => null },
        },
      ],
    });
    await router.push("/");
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(MovementsTable, { movements: [PRODUCTION_OUTPUT] }),
          ),
      },
      {
        attachTo: document.body,
        global: { plugins: [router] },
      },
    );
    const row = wrapper.get("tbody tr");

    expect(row.text()).toContain("Entrada de produção");
    expect(row.get('[data-part="order-link"]').text()).toBe("OP-2026-084");
    expect(wrapper.getComponent(RouterLink).props("to")).toEqual({
      name: "producao-ordem",
      params: { orderId: PRODUCTION_OUTPUT.reference!.id },
    });
    expect(row.get('[data-part="reason"]').text()).toBe(
      "Produção: Molho de Tomate Rústico",
    );
    await row
      .get('button[aria-label^="Ações"]')
      .trigger("keydown", { key: "Enter" });
    await flushPromises();
    const items = [...document.querySelectorAll('[role="menuitem"]')].map(
      (item) => item.textContent?.trim(),
    );
    expect(items).not.toContain("Estornar");
  });

  it("shows a sale line with its type, its posting code and no reversal", async () => {
    // Transactions 17 · case 10
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: "/", component: { render: () => null } }],
    });
    await router.push("/");
    wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(MovementsTable, { movements: [SALE_CONSUMPTION] }),
          ),
      },
      {
        attachTo: document.body,
        global: { plugins: [router] },
      },
    );
    const row = wrapper.get("tbody tr");

    expect(row.get('[data-type="sale_consumption"]').text()).toBe(
      "Consumo de vendas",
    );
    expect(row.get('[data-part="posting-code"]').text()).toBe("VD-2026-001");
    await row
      .get('button[aria-label^="Ações"]')
      .trigger("keydown", { key: "Enter" });
    await flushPromises();
    const items = [...document.querySelectorAll('[role="menuitem"]')].map(
      (item) => item.textContent?.trim(),
    );
    expect(items).not.toContain("Estornar");
  });
});
