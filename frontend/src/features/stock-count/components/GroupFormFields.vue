<script setup lang="ts">
import { Info, Tag } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseField, BaseIconTile, BaseInput, BaseTextarea } from '@/shared/components'

import { GROUP_DESCRIPTION_MAX, GROUP_NAME_MAX } from '../constants'

const { nameError = undefined, descriptionError = undefined, routines = [] } = defineProps<{
  nameError?: string
  descriptionError?: string
  /** The routines that use the group (all of them, from the detail); none on the create screen. */
  routines?: { id: string; name: string }[]
}>()

const name = defineModel<string>('name', { required: true })
const description = defineModel<string>('description', { required: true })
const emit = defineEmits<{ blurName: []; blurDescription: [] }>()

const routinesNotice = computed(() =>
  routines.length > 0
    ? `Rotinas vinculadas: ${routines.map((routine) => routine.name).join(' · ')} · O vínculo é definido no cadastro de cada rotina.`
    : 'Este grupo ainda não está em nenhuma rotina. O vínculo é definido no cadastro de cada rotina.',
)
</script>

<template>
  <section aria-labelledby="group-data-title" class="flex flex-col gap-5">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Tag" size="sm" />
      <div>
        <h2 id="group-data-title" class="text-base font-semibold text-text">Dados do grupo</h2>
        <p class="mt-0.5 text-sm text-text-muted">Nome e descrição para identificar o grupo.</p>
      </div>
    </div>
    <BaseField label="Nome do grupo" :error="nameError" required data-field="name">
      <BaseInput v-model="name" :maxlength="GROUP_NAME_MAX" placeholder="Ex.: Bebidas do Salão" :invalid="Boolean(nameError)" @blur="emit('blurName')" />
    </BaseField>
    <BaseField label="Descrição (opcional)" :error="descriptionError" data-field="description">
      <BaseTextarea
        v-model="description"
        :rows="3"
        counter
        :maxlength="GROUP_DESCRIPTION_MAX"
        placeholder="Ex.: Garrafas e latas da geladeira do salão"
        :invalid="Boolean(descriptionError)"
        @blur="emit('blurDescription')"
      />
    </BaseField>
    <BaseAlert data-part="routines-notice" tone="neutral" :icon="Info">{{ routinesNotice }}</BaseAlert>
  </section>
</template>
