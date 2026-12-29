<script setup lang="ts">
import { ClipboardList } from '@lucide/vue'

import { BaseCard, BaseField, BaseInput, BaseSectionHeader, BaseSelect, BaseTextarea } from '@/shared/components'

import { PURCHASE_LIST_STATUS_OPTIONS } from '../constants'
import { PURCHASE_LIST_DESCRIPTION_MAX, PURCHASE_LIST_NAME_MAX } from '../schemas/purchase-list.schema'
import type { PurchaseListStatus } from '../types'

const { nameError, descriptionError, showStatus = false, disabled = false } = defineProps<{
  nameError?: string
  descriptionError?: string
  /** Only the edit form: a new list is born Ativa. */
  showStatus?: boolean
  disabled?: boolean
}>()

const name = defineModel<string>('name', { required: true })
const description = defineModel<string>('description', { required: true })
const status = defineModel<PurchaseListStatus>('status', { default: 'active' })

const emit = defineEmits<{ editName: []; editDescription: [] }>()

const statusOptions = PURCHASE_LIST_STATUS_OPTIONS.map((option) => ({ ...option }))
</script>

<template>
  <BaseCard>
    <BaseSectionHeader title="Dados da lista" :icon="ClipboardList" />
    <div class="mt-5 flex flex-col gap-4">
      <div class="grid gap-4 sm:grid-cols-3">
        <BaseField label="Nome da lista" :error="nameError" required data-field="name" :class="showStatus ? 'sm:col-span-2' : 'sm:col-span-3'">
          <BaseInput
            v-model="name"
            name="purchase-list-name"
            autocomplete="off"
            :maxlength="PURCHASE_LIST_NAME_MAX"
            placeholder="Ex.: Hortifrúti da semana"
            :disabled="disabled"
            @update:model-value="emit('editName')"
          />
        </BaseField>
        <BaseField v-if="showStatus" label="Situação" data-field="status">
          <BaseSelect v-model="status" :options="statusOptions" :disabled="disabled" />
        </BaseField>
      </div>
      <BaseField label="Descrição (opcional)" :error="descriptionError" data-field="description">
        <BaseTextarea
          v-model="description"
          name="purchase-list-description"
          :rows="3"
          :maxlength="PURCHASE_LIST_DESCRIPTION_MAX"
          counter
          placeholder="Ex.: Hortaliças e frutas compradas toda semana."
          :disabled="disabled"
          @update:model-value="emit('editDescription')"
        />
      </BaseField>
    </div>
  </BaseCard>
</template>
