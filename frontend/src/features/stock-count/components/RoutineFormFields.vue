<script setup lang="ts">
import { Lock, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseField, BaseIconTile, BaseInput, BaseSelect, BaseTextarea, type SelectOption } from '@/shared/components'

import { ROUTINE_NAME_MAX, TEXT_MAX } from '../constants'
import type { Modality, Responsible } from '../types'
import ModalityCards from './ModalityCards.vue'

const { responsibles, modalityLocked = false } = defineProps<{
  responsibles: Responsible[]
  /** The routine already started a count: the modality does not change (Stock-Count 03 D7). */
  modalityLocked?: boolean
  nameError?: string
  instructionsError?: string
  responsibleError?: string
  modalityError?: string
}>()

const name = defineModel<string>('name', { required: true })
const instructions = defineModel<string>('instructions', { required: true })
const responsibleId = defineModel<string | null>('responsibleId', { required: true })
const modality = defineModel<Modality>('modality', { required: true })
const emit = defineEmits<{ blur: [field: 'name' | 'instructions' | 'defaultResponsibleId'] }>()

const ROLE_LABELS: Record<Responsible['role'], string> = { admin: 'Administrador', stockist: 'Estoquista' }
const responsibleOptions = computed<SelectOption[]>(() =>
  responsibles.map((person) => ({ value: person.id, label: `${person.name} (${ROLE_LABELS[person.role]})` })),
)
</script>

<template>
  <section aria-labelledby="routine-data-title" class="flex flex-col gap-5">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Tag" size="sm" />
      <div>
        <h2 id="routine-data-title" class="text-base font-semibold text-text">Dados da rotina</h2>
        <p class="mt-0.5 text-sm text-text-muted">Identificação, instruções e responsável padrão.</p>
      </div>
    </div>

    <BaseField label="Nome da rotina" :error="nameError" required data-field="name">
      <BaseInput
        v-model="name"
        :maxlength="ROUTINE_NAME_MAX"
        placeholder="Ex.: Contagem Semanal de Bebidas"
        :invalid="Boolean(nameError)"
        @blur="emit('blur', 'name')"
      />
    </BaseField>
    <BaseField label="Instruções para quem conta (opcional)" :error="instructionsError" data-field="instructions">
      <BaseTextarea
        v-model="instructions"
        :rows="4"
        counter
        :maxlength="TEXT_MAX"
        placeholder="Ex.: Conferir garrafas fechadas na geladeira do salão"
        :invalid="Boolean(instructionsError)"
        @blur="emit('blur', 'instructions')"
      />
    </BaseField>

    <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
      <div class="flex flex-col gap-1.5">
        <BaseField label="Responsável padrão" :error="responsibleError" required data-field="defaultResponsibleId">
          <BaseSelect
            :model-value="responsibleId"
            :options="responsibleOptions"
            placeholder="Escolha quem conta"
            :invalid="Boolean(responsibleError)"
            @update:model-value="
              responsibleId = $event as string | null;
              emit('blur', 'defaultResponsibleId')
            "
          />
        </BaseField>
        <p class="text-xs text-text-muted">Quem recebe a contagem quando ela abre. Pode ser trocado em cada contagem.</p>
      </div>
      <!-- The whole width: two option cards side by side (Stock-Count 14 §6.7) -->
      <div class="flex flex-col gap-1.5 md:col-span-2" data-field="modality">
        <p id="modality-label" class="text-xs font-semibold tracking-wider text-text-body uppercase" aria-hidden="true">Modalidade</p>
        <ModalityCards v-model="modality" :disabled="modalityLocked" />
        <p v-if="modalityError" class="text-sm text-danger-text" role="alert">{{ modalityError }}</p>
        <p v-if="modalityLocked" data-part="modality-locked" class="flex items-start gap-1.5 text-xs text-text-muted">
          <Lock class="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
          Modalidade travada: esta rotina já iniciou contagens e a modalidade não muda depois disso.
        </p>
        <p v-else class="text-xs text-text-muted">
          Cega: quem conta não vê saldo, custo nem diferença. Só o admin escolhe Aberta, e a escolha não muda depois que a rotina inicia uma
          contagem.
        </p>
      </div>
    </div>
  </section>
</template>
