<script setup lang="ts">
import { UserRound } from '@lucide/vue'
import { computed } from 'vue'

import { BaseField, BaseIconTile, BaseSegmentedControl, BaseSelect, BaseTextarea, type SelectOption } from '@/shared/components'

import { MODALITY_OPTIONS, TEXT_MAX } from '../constants'
import type { Modality, Responsible } from '../types'

const { responsibles, locked = false, self } = defineProps<{
  responsibles: Responsible[]
  /** The stockist: counts for themselves, blind (D4); the fields show it, disabled. */
  locked?: boolean
  /** Who is using the screen, for the locked responsible. */
  self: { id: string; name: string } | null
  responsibleError?: string
  instructionsError?: string
}>()

const responsibleId = defineModel<string | null>('responsibleId', { required: true })
const modality = defineModel<Modality>('modality', { required: true })
const instructions = defineModel<string>('instructions', { required: true })

const ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista' }
const options = computed<SelectOption[]>(() =>
  locked
    ? self
      ? [{ value: self.id, label: `${self.name} (Estoquista)` }]
      : []
    : responsibles.map((person) => ({ value: person.id, label: `${person.name} (${ROLE_LABELS[person.role]})` })),
)
</script>

<template>
  <section aria-labelledby="settings-title" class="flex flex-col gap-5">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="UserRound" size="sm" />
      <div>
        <h2 id="settings-title" class="text-base font-semibold text-text">Responsável e modalidade</h2>
        <p class="mt-0.5 text-sm text-text-muted">Quem conta e se o saldo aparece durante a contagem.</p>
      </div>
    </div>
    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <div class="flex flex-col gap-1.5">
        <BaseField label="Responsável" :error="responsibleError" required data-field="responsible">
          <BaseSelect
            :model-value="locked ? (self?.id ?? null) : responsibleId"
            :options="options"
            placeholder="Escolha quem conta"
            :disabled="locked"
            :invalid="Boolean(responsibleError)"
            @update:model-value="responsibleId = $event as string | null"
          />
        </BaseField>
        <p class="text-xs text-text-muted">Só o admin escolhe. O estoquista cria a contagem para si.</p>
      </div>
      <div class="flex flex-col gap-1.5" data-field="modality">
        <p class="text-xs font-semibold tracking-wider text-text-body uppercase" aria-hidden="true">Modalidade</p>
        <BaseSegmentedControl
          :model-value="locked ? 'blind' : modality"
          :options="MODALITY_OPTIONS"
          legend="Modalidade"
          block
          :disabled="locked"
          @update:model-value="modality = $event as Modality"
        />
        <p class="text-xs text-text-muted">Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta.</p>
      </div>
    </div>
    <BaseField label="Instruções para quem conta (opcional)" :error="instructionsError" data-field="instructions">
      <BaseTextarea
        v-model="instructions"
        :rows="3"
        counter
        :maxlength="TEXT_MAX"
        placeholder="Ex.: Contar primeiro a geladeira do salão e depois o mezanino."
      />
    </BaseField>
  </section>
</template>
