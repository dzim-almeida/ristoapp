import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import { CYCLES } from "../test-support/fixtures";
import type { Cycle } from "../schemas/cmv.schema";
import CmvCyclesChart from "./CmvCyclesChart.vue";

const many = (count: number): Cycle[] =>
  Array.from({ length: count }, (_, index) => ({
    ...CYCLES[0]!,
    end: {
      ...CYCLES[0]!.end,
      execution: {
        id: `00000000-0000-4000-8000-${String(index).padStart(12, "0")}`,
        code: `CT-${index}`,
      },
    },
    total: String(100 + index),
  }));

describe("CmvCyclesChart", () => {
  it("draws one bar per closed cycle, with its value and its days", () => {
    const wrapper = mount(CmvCyclesChart, { props: { cycles: CYCLES } });
    expect(wrapper.findAll('[data-part="chart-bar"]')).toHaveLength(3);
    expect(
      wrapper.findAll('[data-part="chart-value"]').map((node) => node.text()),
    ).toEqual(["R$ 689,40", "R$ 1.436,05", "R$ 761,20"]);
    expect(wrapper.findAll('[data-part="chart-label"]')[0]!.text()).toMatch(
      /^\d{2}\/\d{2} a \d{2}\/\d{2}$/,
    );
    expect(wrapper.get('[data-part="chart-subtitle"]').text()).toContain(
      "A soma das barras é o CMV fechado do período.",
    );
  });

  it("draws only the last 8 cycles", () => {
    const cycles = many(10);
    const wrapper = mount(CmvCyclesChart, { props: { cycles } });
    expect(wrapper.findAll('[data-part="chart-bar"]')).toHaveLength(8);
    // the oldest two are left out
    expect(wrapper.findAll('[data-part="chart-value"]')[0]!.text()).toBe(
      "R$ 102,00",
    );
    expect(wrapper.get('[data-part="chart-subtitle"]').text()).toContain(
      "os 8 mais recentes",
    );
  });

  it("sizes the tallest bar against a round ceiling of the axis", () => {
    const wrapper = mount(CmvCyclesChart, { props: { cycles: CYCLES } });
    // 1.436,05 → ceiling 2.000
    expect(wrapper.text()).toContain("R$ 2.000");
    expect(
      parseFloat(
        (wrapper.findAll('[data-part="chart-bar"]')[1]!.element as HTMLElement)
          .style.height,
      ),
    ).toBeCloseTo(71.8, 1);
  });
});
