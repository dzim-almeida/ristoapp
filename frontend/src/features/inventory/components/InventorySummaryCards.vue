<script setup lang="ts">
import { Layers, Package, TriangleAlert, Wallet } from "@lucide/vue";
import { computed } from "vue";

import { BaseStatCard } from "@/shared/components";
import { formatMoney } from "@/shared/utils/decimal";

import type { ItemsSummary } from "../types";

const { summary, loading, error, showValue, belowMinimumActive } = defineProps<{
  summary: ItemsSummary | null;
  loading: boolean;
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean;
  /** The value card is hidden from cooks (decision 16). */
  showValue: boolean;
  /** The list is filtered by "below minimum": the card is pressed (decision 21). */
  belowMinimumActive: boolean;
}>();

const emit = defineEmits<{ toggleBelowMinimum: [] }>();

const unavailable = computed(() => error || !summary);
const value = <T,>(read: (data: ItemsSummary) => T): T | string =>
  unavailable.value || !summary ? "—" : read(summary);
</script>

<template>
  <div class="@container">
    <!-- Columns by the width the cards really get (container query): four cards side by side
         only when "R$ 72.480,50" fits, so at 1280 px with the sidebar open they go two by two -->
    <ul
      data-part="summary"
      :class="[
        'grid grid-cols-1 gap-4 @xl:grid-cols-2',
        showValue ? '@5xl:grid-cols-4' : '@3xl:grid-cols-3',
      ]"
    >
      <li v-if="showValue">
        <BaseStatCard
          label="Valor total em estoque"
          :value="value((data) => formatMoney(data.total_stock_value))"
          :icon="Wallet"
          tone="brand"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard
          label="Insumos ativos"
          :value="value((data) => data.active_items)"
          :icon="Package"
          :loading="loading"
        />
      </li>
      <li>
        <!-- Filtering is reading: clickable for every role (Inventory 05 D3) -->
        <BaseStatCard
          label="Abaixo do mínimo"
          :value="value((data) => data.below_minimum)"
          :icon="TriangleAlert"
          tone="amber"
          :loading="loading"
          interactive
          :pressed="belowMinimumActive"
          class="w-full"
          @click="emit('toggleBelowMinimum')"
        />
      </li>
      <li>
        <BaseStatCard
          label="Categorias ativas"
          :value="value((data) => data.active_categories)"
          :icon="Layers"
          :loading="loading"
        />
      </li>
    </ul>
  </div>
</template>
