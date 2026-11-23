<script setup lang="ts">
import { CircleAlert, Undo2 } from '@lucide/vue'

import { BaseIconTile } from '@/shared/components'
</script>

<template>
  <ul data-part="guidance" class="grid grid-cols-1 gap-4 md:grid-cols-2">
    <!-- The two cards at the foot of the frame 640:2, with their text: no dialog (user decision
         2026-11-19, in place of the HelpDialog of Sales 10 §9.6) -->
    <li class="flex items-start gap-4 rounded-2xl border border-border bg-surface p-5">
      <BaseIconTile :icon="Undo2" tone="success" size="md" look="soft" />
      <div class="flex min-w-0 flex-col gap-1 text-xs">
        <h2 class="font-bold tracking-wide text-text uppercase">Como estornar um lançamento?</h2>
        <p class="leading-relaxed text-text-muted">
          Se um lançamento foi feito por engano, abra-o e use "Estornar lançamento". O estoque volta ao que era, com o custo
          médio refeito. O sistema pede a sua senha e uma justificativa.
        </p>
      </div>
    </li>
    <li class="flex items-start gap-4 rounded-2xl border border-border bg-surface p-5">
      <BaseIconTile :icon="CircleAlert" tone="brand" size="md" look="soft" />
      <div class="flex min-w-0 flex-col gap-1 text-xs">
        <h2 class="font-bold tracking-wide text-text uppercase">O que é uma divergência?</h2>
        <p class="leading-relaxed text-text-muted">
          Quando falta saldo para cobrir uma venda, o sistema baixa até zerar e registra a diferença. Depois de lançar a compra,
          use "Resolver divergência".
        </p>
      </div>
    </li>
  </ul>
</template>
