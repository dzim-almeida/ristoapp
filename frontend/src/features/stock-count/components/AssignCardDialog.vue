<script setup lang="ts">
// "Atribuir o cartão {nome}" (Stock-Count 56 §8.7): the admin hands the card to anyone, cook included, or assumes it.
import { UserRoundCog } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog, BaseField, BaseSelect, type SelectOption } from '@/shared/components'

import { RESPONSIBLE_ROLE_LABELS } from '../constants'
import type { Card, Responsible } from '../types'

const { card, responsibles, selfId, pending = false, error = null } = defineProps<{
  card: Pick<Card, 'name' | 'responsible'>
  /** Admin, stockist and cook (`useResponsibles(isAdmin, { withCooks: true })`). */
  responsibles: Responsible[]
  /** Who is using the screen: "Assumir eu mesmo" assigns to this id. */
  selfId: string
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [responsibleId: string] }>()

const chosen = ref<string | null>(null)
watch(
  () => [open.value, card.responsible?.id] as const,
  ([isOpen]) => {
    if (isOpen) chosen.value = card.responsible?.id ?? null
  },
  { immediate: true },
)

const options = computed<SelectOption[]>(() => responsibles.map((person) => ({ value: person.id, label: `${person.name} (${RESPONSIBLE_ROLE_LABELS[person.role]})` })))
const canAssume = computed(() => card.responsible?.id !== selfId)
const unchanged = computed(() => chosen.value === null || chosen.value === card.responsible?.id)
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="`Atribuir o cartão ${card.name}`"
    description="Quem é responsável mede e envia o cartão. As medições já feitas ficam com quem as fez."
    :icon="UserRoundCog"
    :dismissible="!pending"
  >
    <div class="flex flex-col gap-4">
      <BaseButton v-if="canAssume" data-part="assume" variant="secondary" :disabled="pending" @click="emit('confirm', selfId)">Assumir eu mesmo</BaseButton>
      <BaseField label="Novo responsável" :error="error ?? undefined" required>
        <BaseSelect
          :model-value="chosen"
          :options="options"
          placeholder="Escolha quem conta"
          :invalid="Boolean(error)"
          @update:model-value="chosen = $event as string | null"
        />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="unchanged" :loading="pending" @click="chosen && emit('confirm', chosen)">Atribuir</BaseButton>
    </template>
  </BaseDialog>
</template>
