<script setup lang="ts">
import { ScanLine } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseQrScanner } from '@/shared/components'
import { parseLotQr } from '@/shared/utils/lot-qr'

// The reader above the panel, so the form does not grow (D2)
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ read: [lotId: string] }>()

const error = ref<string | null>(null)
watch(open, (isOpen) => {
  if (isOpen) error.value = null
})

function onDecode(text: string): void {
  const qr = parseLotQr(text)
  if (!qr) {
    error.value = 'Este QR Code não é de uma etiqueta do RistoApp.'
    return
  }
  emit('read', qr.lotId)
  open.value = false
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Ler QR Code do lote" description="Aponte a câmera para a etiqueta do pote." :icon="ScanLine" size="sm">
    <div class="flex flex-col gap-4">
      <BaseQrScanner :active="open" @decode="onDecode" />
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Fechar</BaseButton>
    </template>
  </BaseDialog>
</template>
