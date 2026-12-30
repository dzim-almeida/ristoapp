<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'

import { BaseAlert, BaseButton } from '@/shared/components'

const { title, subtitle, inactive = false, canReactivate = false, reactivating = false } = defineProps<{
  title: string
  subtitle: string
  /** The recipe is inactive: a notice above the form (Tech-spec 07 §9.1). */
  inactive?: boolean
  /** Who writes may reactivate it from the notice. */
  canReactivate?: boolean
  reactivating?: boolean
}>()

const emit = defineEmits<{ back: []; reactivate: [] }>()
</script>

<template>
  <header class="flex flex-col gap-1">
    <div class="pb-3">
      <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="emit('back')">Voltar para Fichas Técnicas</BaseButton>
    </div>
    <h1 id="recipe-form-title" tabindex="-1" class="text-2xl font-bold tracking-tight break-words text-text outline-none">{{ title }}</h1>
    <p data-part="subtitle" class="text-sm text-text-muted">{{ subtitle }}</p>
    <BaseAlert v-if="inactive" class="mt-4" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Esta ficha está inativa. Ela não entra nos indicadores do painel.</span>
        <BaseButton v-if="canReactivate" variant="secondary" size="sm" :loading="reactivating" @click="emit('reactivate')">Reativar</BaseButton>
      </div>
    </BaseAlert>
  </header>
</template>
