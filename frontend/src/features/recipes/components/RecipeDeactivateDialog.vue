<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert, BaseConfirmDialog } from '@/shared/components'

import type { PendingDeactivation } from '../composables/useRecipeStatusActions'

const { pending, loading = false, error = null } = defineProps<{
  pending: PendingDeactivation | null
  loading?: boolean
  /** Message of a failed deactivation. */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [] }>()

const usages = computed(() => pending?.usages ?? null)
/** Users beyond the 20 the API lists (Tech-spec 03 §4.8). */
const more = computed(() => (usages.value ? usages.value.total - usages.value.recipes.length : 0))
</script>

<template>
  <BaseConfirmDialog
    v-model:open="open"
    title="Inativar ficha?"
    confirm-label="Inativar"
    tone="danger"
    :loading="loading"
    @confirm="emit('confirm')"
  >
    <div v-if="pending" class="flex flex-col gap-3">
      <p>{{ pending.recipe.name }} sai dos indicadores do painel. Você pode reativá-la depois.</p>
      <!-- A sub-recipe: its semi-prepared item goes with it, and the recipes that use it are named -->
      <template v-if="usages">
        <p v-if="usages.total === 0">O insumo semi-preparado também será inativado.</p>
        <template v-else>
          <p>Esta sub-receita é usada por {{ usages.total }} ficha(s) ativa(s):</p>
          <ul data-part="usages" class="list-disc pl-5">
            <li v-for="user in usages.recipes" :key="user.id">{{ user.name }}</li>
            <li v-if="more > 0">e mais {{ more }}</li>
          </ul>
          <p>As fichas continuam válidas, com um aviso no ingrediente.</p>
        </template>
      </template>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
  </BaseConfirmDialog>
</template>
