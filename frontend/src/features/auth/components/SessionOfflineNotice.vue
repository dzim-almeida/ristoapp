<script setup lang="ts">
import { RefreshCw, WifiOff } from '@lucide/vue'
import { useEventListener } from '@vueuse/core'

import { BaseAlert, BaseButton, BrandLogo } from '@/shared/components'

const props = withDefaults(defineProps<{ retrying?: boolean }>(), { retrying: false })

const emit = defineEmits<{ retry: [] }>()

function retry(): void {
  if (!props.retrying) emit('retry')
}

// Tries again by itself as soon as the connection comes back
useEventListener(window, 'online', retry)
</script>

<template>
  <div class="flex min-h-dvh items-center justify-center bg-background px-4">
    <div class="flex w-full max-w-md flex-col items-center gap-6">
      <BrandLogo size="lg" />
      <BaseAlert tone="neutral" title="Sem conexão com o servidor" :icon="WifiOff" live class="w-full">
        Verifique sua internet. Sua sessão continua salva neste dispositivo.
      </BaseAlert>
      <BaseButton :loading="retrying" :leading-icon="RefreshCw" @click="retry">
        Tentar novamente
      </BaseButton>
    </div>
  </div>
</template>
