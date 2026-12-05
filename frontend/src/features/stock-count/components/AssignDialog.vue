<script setup lang="ts">
import { UserRoundCheck, UsersRound } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog, BaseField, BaseOptionCard, BaseOptionCardGroup, BaseSelect, type SelectOption } from '@/shared/components'

import { EXECUTION_STATUS_BADGES } from '../constants'
import type { Execution, Responsible } from '../types'

const { execution, responsibles, selfId, pending = false, error = null } = defineProps<{
  execution: Pick<Execution, 'code' | 'status' | 'responsible'>
  responsibles: Responsible[]
  /** Who is using the screen: assuming is assigning to oneself. */
  selfId: string
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [responsibleId: string] }>()

const mode = ref<string | null>(null)
const chosen = ref<string | null>(null)

const ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista' }
// Another person: never the current responsible
const options = computed<SelectOption[]>(() =>
  responsibles
    .filter((person) => person.id !== execution.responsible.id)
    .map((person) => ({ value: person.id, label: `${person.name} (${ROLE_LABELS[person.role]})` })),
)
const target = computed(() => (mode.value === 'assume' ? selfId : mode.value === 'assign' ? chosen.value : null))
const subtitle = computed(
  () => `${execution.code} · ${EXECUTION_STATUS_BADGES[execution.status].label} · Hoje o responsável é ${execution.responsible.name}.`,
)

function confirm(): void {
  if (target.value) emit('confirm', target.value)
}

watch(open, (isOpen) => {
  if (isOpen) return
  mode.value = null
  chosen.value = null
})
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Quem conta a ${execution.code}?`" :description="subtitle" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <BaseOptionCardGroup v-model="mode" legend="Quem conta" :columns="1">
        <BaseOptionCard value="assume" title="Assumir a contagem" description="Você passa a ser o responsável e pode medir." :icon="UserRoundCheck" />
        <BaseOptionCard value="assign" title="Atribuir a outra pessoa" description="Escolha um administrador ou estoquista ativo." :icon="UsersRound" />
      </BaseOptionCardGroup>
      <BaseField v-if="mode === 'assign'" label="Novo responsável" :error="error ?? undefined" required>
        <BaseSelect
          :model-value="chosen"
          :options="options"
          placeholder="Escolha quem conta"
          @update:model-value="chosen = $event as string | null"
        />
      </BaseField>
      <p v-else-if="error" class="text-sm text-danger-text" role="alert">{{ error }}</p>
      <p class="text-sm text-text-muted">As medições já feitas continuam com a autoria de quem as fez.</p>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!target" :loading="pending" @click="confirm">Confirmar</BaseButton>
    </template>
  </BaseDialog>
</template>
