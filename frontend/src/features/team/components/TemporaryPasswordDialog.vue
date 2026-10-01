<script setup lang="ts">
import { Check, Lock } from '@lucide/vue'
import { computed, ref, watchEffect } from 'vue'

import { BaseAlert, BaseButton, BaseCopyButton, BaseDialog } from '@/shared/components'

import { TEMPORARY_PASSWORD_VALID_DAYS } from '../constants'

const { open, variant, name, email, password } = defineProps<{
  /** Open while there is a password in hand. */
  open: boolean
  /** created: right after the registration; reset: "Gerar nova senha provisória". */
  variant: 'created' | 'reset'
  name: string
  email: string
  /** Shown once: kept only in this prop and in the panel (Team 05 §9.3). */
  password: string
}>()

const emit = defineEmits<{ finish: [] }>()

// The view drops the member with the password: during the close animation the
// text keeps the last name and e-mail instead of "para  ()"
const shownName = ref(name)
const shownEmail = ref(email)
watchEffect(() => {
  if (!open) return
  shownName.value = name
  shownEmail.value = email
})

const lead = computed(() => (variant === 'created' ? 'Credencial emitida com sucesso para' : 'Nova credencial emitida para'))
const tail = computed(() => (variant === 'reset' ? ' A senha anterior deixou de funcionar.' : ''))

// Spaced characters: a screen reader spells "K 7 Q M" instead of an unreadable word
const spoken = computed(() => [...password].join(' '))
</script>

<template>
  <!-- Not dismissible: closing by mistake would lose the password (Team 05 D2) -->
  <BaseDialog :open="open" title="Senha Provisória Gerada" :icon="Lock" icon-tone="brand" size="md" :dismissible="false">
    <!-- Measures of the Figma modal (225:765): 12 px text, dark panel with 16 px padding -->
    <p class="text-xs/5 text-text-body">
      {{ lead }} <span class="font-semibold text-text">{{ shownName }}</span> (<span class="font-medium text-text-body">{{ shownEmail }}</span>).{{ tail }}
    </p>

    <div v-if="open" class="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/10 bg-secret p-4">
      <div class="flex min-w-0 flex-col gap-1">
        <p class="text-2xs font-semibold tracking-wider text-white/60 uppercase">Senha temporária</p>
        <!-- select-all: one click selects it for a manual copy when the clipboard fails -->
        <p data-part="password" aria-hidden="true" class="font-mono text-xl font-bold tracking-widest break-all text-secret-text select-all">{{ password }}</p>
        <span data-part="password-spoken" class="sr-only">{{ spoken }}</span>
      </div>
      <BaseCopyButton variant="on-dark" label="Copiar Senha" :value="password" />
    </div>

    <p class="text-xs text-text-muted">
      Válida por {{ TEMPORARY_PASSWORD_VALID_DAYS }} dias. No primeiro acesso, o colaborador cria uma senha nova.
    </p>

    <BaseAlert tone="danger" title="Atenção crítica:">
      Esta senha temporária não poderá ser visualizada novamente após o fechamento desta janela. Certifique-se de
      encaminhá-la para o colaborador antes de concluir.
    </BaseAlert>

    <template #footer>
      <BaseButton size="sm" :leading-icon="Check" @click="emit('finish')">Concluir e Fechar</BaseButton>
    </template>
  </BaseDialog>
</template>
