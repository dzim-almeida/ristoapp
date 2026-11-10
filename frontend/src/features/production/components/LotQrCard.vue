<script setup lang="ts">
import { BaseCopyButton, BaseQrCode } from '@/shared/components'

const { code, qrValue } = defineProps<{
  code: string
  /** The lot only, without the portion (D3). */
  qrValue: string
}>()
</script>

<template>
  <section aria-labelledby="lot-code-title" class="flex flex-col gap-5 rounded-2xl border border-border/90 bg-surface p-6 shadow-field sm:flex-row sm:items-center">
    <div class="shrink-0 self-center rounded-xl border border-border bg-surface p-3 text-text">
      <BaseQrCode data-part="lot-qr" :value="qrValue" :size="120" :label="`QR Code do lote ${code}`" :data-value="qrValue" />
    </div>
    <div class="flex min-w-0 flex-col gap-3">
      <h2 id="lot-code-title" class="text-base font-semibold text-text">Código do Lote</h2>
      <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-surface-muted py-1.5 pr-1.5 pl-3">
        <span class="font-mono text-sm font-bold tracking-wide whitespace-nowrap text-text">{{ code }}</span>
        <BaseCopyButton :value="code" label="Copiar código" />
      </div>
      <p class="text-xs text-text-muted">Leia o QR Code da etiqueta para abrir este lote ou dar baixa. Sem câmera, digite o código.</p>
    </div>
  </section>
</template>
