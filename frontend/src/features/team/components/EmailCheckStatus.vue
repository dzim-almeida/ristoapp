<script setup lang="ts">
import { CircleAlert, CircleCheck } from '@lucide/vue'

import { BaseAlert, BaseSpinner } from '@/shared/components'

import type { EmailCheckState } from '../composables/useEmailCheck'

const { state, part } = defineProps<{
  state: EmailCheckState
  /** icon: inside the field (trailing slot); message: under the field (Team 05 §8). */
  part: 'icon' | 'message'
}>()
</script>

<template>
  <span v-if="part === 'icon'" data-part="email-check-icon" class="flex size-11 items-center justify-center">
    <BaseSpinner v-if="state === 'checking'" size="sm" label="Verificando e-mail" />
    <CircleCheck v-else-if="state === 'available'" class="size-4 text-success" aria-hidden="true" />
    <CircleAlert v-else-if="state === 'already_member' || state === 'email_in_use'" class="size-4 text-danger" aria-hidden="true" />
  </span>

  <!-- Always in the DOM: a live region only announces what changes inside it -->
  <div v-else data-part="email-check-message" aria-live="polite">
    <!-- Information, not an error: the blocking answers go to the field error -->
    <BaseAlert v-if="state === 'available'" tone="success" class="py-3 text-xs">
      <strong class="font-bold">Novo usuário elegível:</strong> Será gerado um primeiro acesso com credencial provisória exclusiva.
    </BaseAlert>
    <p v-else-if="state === 'unknown'" class="text-xs text-text-muted">
      Não foi possível verificar o e-mail agora. Ele será conferido ao salvar.
    </p>
  </div>
</template>
