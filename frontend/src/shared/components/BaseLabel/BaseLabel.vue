<script setup lang="ts">
import { computed } from 'vue'

import BaseQrCode from '../BaseQrCode/BaseQrCode.vue'

// Sanitary label of 60 x 40 mm (frame 537-2). Generic on purpose (UI-09 D1): the feature
// builds every line; shared/ knows nothing about lots.
export interface BaseLabelProps {
  /** "MOLHO DE TOMATE BASE - 2 L": one line, cut with an ellipsis. */
  title: string
  lotLine: string
  portionLine?: string
  producedLine: string
  /** "VALIDADE 06/11/26 14:32": boxed, the most visible line. */
  expiryLine: string
  conservationLine?: string
  qrValue: string
  footerLines: string[]
  /** 1 = the real 60 x 40 mm; the preview enlarges it. */
  scale?: number
}

const props = withDefaults(defineProps<BaseLabelProps>(), { scale: 1 })

const accessibleName = computed(() =>
  ['Etiqueta: ' + props.title, props.portionLine, props.expiryLine].filter(Boolean).join(', '),
)
</script>

<template>
  <div role="img" :aria-label="accessibleName" class="base-label" :style="{ '--label-mm': `${props.scale}mm` }">
    <p data-part="title" :title="title" class="label-title truncate">{{ title }}</p>

    <div class="label-body">
      <div class="label-lines">
        <p class="label-strong">{{ lotLine }}</p>
        <p class="label-produced">{{ producedLine }}</p>
        <p data-part="expiry" class="label-expiry">{{ expiryLine }}</p>
        <p v-if="conservationLine">{{ conservationLine }}</p>
      </div>
      <div class="label-code">
        <p v-if="portionLine" class="label-strong">{{ portionLine }}</p>
        <div class="label-qr">
          <BaseQrCode :value="qrValue" label="QR Code da etiqueta" />
        </div>
      </div>
    </div>

    <div class="label-footer">
      <p v-for="line in footerLines" :key="line" class="truncate">{{ line }}</p>
    </div>
  </div>
</template>

<style scoped>
/* Every size is a multiple of --label-mm, so print (1mm) and the enlarged preview keep the
   same proportions. Black on white: thermal printers have no grey (UI-09 §6.2). */
.base-label {
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  width: calc(var(--label-mm) * 60);
  height: calc(var(--label-mm) * 40);
  padding: calc(var(--label-mm) * 2.4) calc(var(--label-mm) * 2.8) calc(var(--label-mm) * 1.9);
  overflow: hidden;
  background: #fff;
  color: #000;
  font-family: var(--font-sans);
  font-size: calc(var(--label-mm) * 1.67);
  line-height: 1.3;
}

.label-title {
  font-size: calc(var(--label-mm) * 2.64);
  font-weight: 800;
  line-height: 1.25;
  letter-spacing: -0.01em;
}

.label-body {
  display: flex;
  flex: 1 1 auto;
  justify-content: space-between;
  gap: calc(var(--label-mm) * 2);
  min-height: 0;
  margin-top: calc(var(--label-mm) * 1.5);
}

.label-lines {
  display: flex;
  flex-direction: column;
  gap: calc(var(--label-mm) * 0.8);
  min-width: 0;
}

.label-strong {
  font-weight: 700;
}

.label-produced {
  margin-top: calc(var(--label-mm) * 0.6);
}

.label-expiry {
  align-self: flex-start;
  padding: calc(var(--label-mm) * 0.5) calc(var(--label-mm) * 1.1);
  border: calc(var(--label-mm) * 0.4) solid #000;
  font-size: calc(var(--label-mm) * 2.4);
  font-weight: 800;
  line-height: 1.2;
  white-space: nowrap;
}

.label-code {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: calc(var(--label-mm) * 0.8);
  flex-shrink: 0;
}

/* About 17 mm: the link of decision 79 in level M stays readable by the tablet camera */
.label-qr {
  width: calc(var(--label-mm) * 17);
  height: calc(var(--label-mm) * 17);
}

.label-footer {
  margin-top: calc(var(--label-mm) * 1);
  padding-top: calc(var(--label-mm) * 1);
  border-top: calc(var(--label-mm) * 0.2) solid #000;
  font-size: calc(var(--label-mm) * 1.53);
  line-height: 1.3;
}
</style>
