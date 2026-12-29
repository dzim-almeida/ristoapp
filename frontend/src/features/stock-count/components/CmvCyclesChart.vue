<script setup lang="ts">
// "CMV fechado por ciclo" (G03b): one bar per closed cycle, oldest first, the last CHART_CYCLES at most.
// No library: the bars are boxes sized by the share of the axis ceiling.
import { computed } from "vue";

import { formatMoney } from "@/shared/utils/decimal";

import type { Cycle } from "../schemas/cmv.schema";
import { cycleDates } from "../utils";

/** The most cycles drawn: more would squeeze the bars and their labels. */
const CHART_CYCLES = 8;

const { cycles } = defineProps<{ cycles: Cycle[] }>();

const shown = computed(() => cycles.slice(-CHART_CYCLES));

/** The axis ceiling: 1, 2, 2.5, 5 or 10 times a power of ten, so the ticks read round. */
function niceCeiling(max: number): number {
  if (max <= 0) return 1;
  const power = 10 ** Math.floor(Math.log10(max));
  const fraction = max / power;
  const step = [1, 2, 2.5, 5].find((candidate) => fraction <= candidate) ?? 10;
  return step * power;
}
const ceiling = computed(() =>
  niceCeiling(Math.max(...shown.value.map((cycle) => Number(cycle.total)), 0)),
);
const ticks = computed(() => [ceiling.value, ceiling.value / 2, 0]);
const tickText = (value: number) =>
  `R$ ${value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}`;
// A surplus cycle (CMV below zero) draws no bar: the label above it still shows the value
const heightOf = (cycle: Cycle) =>
  `${Math.min(100, Math.max(0, (Number(cycle.total) / ceiling.value) * 100))}%`;
const summary = computed(
  () =>
    `CMV fechado por ciclo: ${shown.value.map((cycle) => `${cycleDates(cycle)}, ${formatMoney(cycle.total)}`).join("; ")}`,
);
const subtitle = computed(() =>
  shown.value.length < cycles.length
    ? `Uma barra por ciclo fechado, os ${shown.value.length} mais recentes. A tabela abaixo traz todos.`
    : "Uma barra por ciclo fechado. A soma das barras é o CMV fechado do período.",
);
</script>

<template>
  <section
    aria-labelledby="cmv-chart-title"
    data-part="cmv-chart"
    class="flex flex-col gap-5 rounded-2xl border border-border/90 bg-surface p-5 shadow-field"
  >
    <div class="flex flex-col gap-0.5">
      <h2 id="cmv-chart-title" class="font-semibold text-text">
        CMV fechado por ciclo
      </h2>
      <p data-part="chart-subtitle" class="text-xs text-text-muted">
        {{ subtitle }}
      </p>
    </div>

    <div role="img" :aria-label="summary" class="flex gap-3">
      <div
        class="flex h-56 flex-col justify-between pb-6 text-right text-2xs text-text-muted tabular-nums"
        aria-hidden="true"
      >
        <span v-for="tick in ticks" :key="tick" class="leading-none">{{
          tickText(tick)
        }}</span>
      </div>
      <!-- On phones each bar keeps its width and the plot scrolls sideways: the values and the dates never overlap -->
      <div class="min-w-0 flex-1 overflow-x-auto" aria-hidden="true">
        <div class="relative" :style="{ minWidth: `${shown.length * 5.5}rem` }">
          <!-- the guides: the ceiling, the half and the zero -->
          <div
            class="absolute inset-x-0 top-0 bottom-6 flex flex-col justify-between"
          >
            <span
              v-for="tick in ticks"
              :key="tick"
              :class="[
                'block border-t',
                tick === 0 ? 'border-border' : 'border-dashed border-divider',
              ]"
            />
          </div>
          <ol class="relative flex h-56 items-stretch gap-2">
            <li
              v-for="cycle in shown"
              :key="cycle.end.execution.id"
              data-part="chart-cycle"
              class="flex min-w-0 flex-1 flex-col"
            >
              <div
                class="flex min-h-0 flex-1 flex-col items-center justify-end"
              >
                <span
                  data-part="chart-value"
                  class="mb-1 text-2xs font-semibold whitespace-nowrap text-text tabular-nums sm:text-xs"
                  >{{ formatMoney(cycle.total) }}</span
                >
                <span
                  data-part="chart-bar"
                  class="block w-full max-w-16 rounded-t-md bg-primary"
                  :style="{ height: heightOf(cycle) }"
                />
              </div>
              <span
                data-part="chart-label"
                class="flex h-6 items-end justify-center text-2xs whitespace-nowrap text-text-muted tabular-nums"
                >{{ cycleDates(cycle) }}</span
              >
            </li>
          </ol>
        </div>
      </div>
    </div>

    <p class="flex items-center gap-2 text-xs text-text-muted">
      <span class="size-2.5 rounded-sm bg-primary" aria-hidden="true" />CMV
      fechado do ciclo
    </p>
  </section>
</template>
