<script setup lang="ts">
import { CircleHelp } from '@lucide/vue'

import { BaseCard, BaseSectionHeader } from '@/shared/components'

import type { Role } from '../types'

// Text only: there is no help center to link to (Auth 23 §2)
defineProps<{ role: Role | null }>()
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-4">
      <BaseSectionHeader title="Esqueci minha senha" description="Precisa recuperar o acesso sem a senha atual?" :icon="CircleHelp" />
      <p data-part="forgot-text" class="text-sm text-text-body">
        {{
          role === 'admin'
            ? 'Como administrador, entre em contato com o suporte do RistoApp.'
            : 'Se você é funcionário, solicite uma credencial provisória ao administrador.'
        }}
      </p>
    </div>
  </BaseCard>
</template>
