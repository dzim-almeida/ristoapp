<script setup lang="ts">
import { Download } from '@lucide/vue'

import { BaseAlert, BaseButton } from '@/shared/components'

const { downloading, error } = defineProps<{ downloading: boolean; error: string }>()
const emit = defineEmits<{ download: [] }>()

const sheets = [
  { name: 'Produções', text: 'Molhos, massas e bases, com o lote inteiro' },
  { name: 'Pratos', text: 'O que vai para o cardápio, com o preço' },
  { name: 'Ingredientes', text: 'O que vai em cada ficha' },
  { name: 'Conservação', text: 'Como cada produção é guardada' },
]
</script>

<template>
  <section aria-labelledby="import-guide-title" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:p-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="min-w-0">
        <h2 id="import-guide-title" class="text-sm font-bold text-text">1. Baixe e preencha o modelo</h2>
        <p class="mt-1 text-xs text-text-muted">
          O modelo já vem com os insumos, as categorias e os modos de conservação ativos da sua empresa.
        </p>
      </div>
      <BaseButton :leading-icon="Download" :loading="downloading" class="max-sm:w-full" @click="emit('download')">Baixar modelo Excel</BaseButton>
    </div>
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    <ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <li v-for="sheet in sheets" :key="sheet.name" class="rounded-xl border border-border bg-surface-muted p-3.5">
        <p class="text-sm font-semibold text-text">{{ sheet.name }}</p>
        <p class="mt-1 text-xs text-text-muted">{{ sheet.text }}</p>
      </li>
    </ul>
  </section>
</template>
