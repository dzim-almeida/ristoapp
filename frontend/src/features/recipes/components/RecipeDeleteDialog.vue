<script setup lang="ts">
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseConfirmDialog, BaseDialog } from '@/shared/components'

import type { PendingDeletion } from '../composables/useRecipeActions'

const { deleting, loading = false, error = null } = defineProps<{
  deleting: PendingDeletion | null
  loading?: boolean
  /** Message of a failure that may be tried again. */
  error?: string | null
}>()

const emit = defineEmits<{ confirm: []; deactivate: []; cancel: [] }>()

const recipe = computed(() => deleting?.recipe)
const refusal = computed(() => deleting?.refusal ?? null)
const close = (open: boolean) => {
  if (!open) emit('cancel')
}
</script>

<template>
  <BaseConfirmDialog
    :open="recipe !== undefined && refusal === null"
    :title="`Excluir ${recipe?.name}?`"
    confirm-label="Excluir"
    tone="danger"
    :loading="loading"
    @update:open="close"
    @confirm="emit('confirm')"
  >
    <div class="flex flex-col gap-3">
      <p>A ficha é apagada e não há como desfazer. O histórico de quem excluiu fica guardado.</p>
      <p v-if="recipe?.recipe_type === 'sub_recipe'">O insumo {{ recipe.name }} e o saldo inicial dele saem do Estoque.</p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
  </BaseConfirmDialog>

  <!-- The recipe was used: the reason of the API and the way out (D2) -->
  <BaseDialog
    :open="recipe !== undefined && refusal !== null"
    title="Não dá para excluir"
    :icon="TriangleAlert"
    size="sm"
    @update:open="close"
  >
    <p class="text-sm text-text-body">{{ refusal }}</p>
    <template #footer>
      <BaseButton variant="secondary" @click="emit('cancel')">Fechar</BaseButton>
      <BaseButton v-if="recipe?.is_active" @click="emit('deactivate')">Inativar</BaseButton>
    </template>
  </BaseDialog>
</template>
