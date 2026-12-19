<script setup lang="ts">
import { Save, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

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
  <!-- At the end of the content; sticks to the bottom of the window while the page is taller (PurchaseDraftBar) -->
  <div class="sticky bottom-4 z-10 rounded-2xl border border-border/90 bg-surface p-4 shadow-popover" data-part="form-bar">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <BaseButton
        v-if="canDelete"
        variant="ghost"
        size="sm"
        class="w-full sm:w-auto"
        :leading-icon="Trash2"
        :disabled="busy"
        :loading="deleting"
        @click="emit('delete')"
      >
        Excluir lista
      </BaseButton>
      <span v-else class="hidden sm:block" />
      <p class="text-sm text-text-body" aria-live="polite">{{ changeCount > 0 ? 'Alterações não salvas' : '' }}</p>
      <div class="flex flex-col-reverse gap-3 sm:flex-row">
        <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" :disabled="busy" @click="emit('cancel')">Cancelar</BaseButton>
        <BaseButton
          size="sm"
          class="w-full sm:w-auto"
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
      </div>
    </div>
  </div>
</template>
