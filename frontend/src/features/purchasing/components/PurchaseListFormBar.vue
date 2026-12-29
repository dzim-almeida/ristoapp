<script setup lang="ts">
import { Save, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseActionBar, BaseButton } from '@/shared/components'

const { changeCount, saving = false, deleting = false, canDelete = false, isNew = false } = defineProps<{
  changeCount: number
  saving?: boolean
  deleting?: boolean
  /** "Excluir lista": only the edit form. */
  canDelete?: boolean
  /** A new list can be saved without changes (it has the typed data only). */
  isNew?: boolean
}>()

const emit = defineEmits<{ delete: []; cancel: []; save: [] }>()

const busy = computed(() => saving || deleting)
const nothingToSave = computed(() => !isNew && changeCount === 0)
const hint = 'Nenhuma alteração para salvar'
</script>

<template>
  <BaseActionBar label="Ações da lista de compra" data-part="form-bar">
    <template v-if="canDelete" #start>
      <BaseButton variant="ghost" size="sm" :leading-icon="Trash2" :disabled="busy" :loading="deleting" @click="emit('delete')">
        Excluir lista
      </BaseButton>
    </template>
    <template #status>{{ changeCount > 0 ? 'Alterações não salvas' : '' }}</template>
    <template #end>
      <BaseButton variant="secondary" size="sm" :disabled="busy" @click="emit('cancel')">Cancelar</BaseButton>
      <BaseButton
        size="sm"
        :leading-icon="Save"
        :disabled="busy || nothingToSave"
        :loading="saving"
        :title="nothingToSave ? hint : undefined"
        :aria-describedby="nothingToSave ? 'purchase-list-save-hint' : undefined"
        @click="emit('save')"
      >
        Salvar lista
      </BaseButton>
      <span v-if="nothingToSave" id="purchase-list-save-hint" class="sr-only">{{ hint }}</span>
    </template>
  </BaseActionBar>
</template>
