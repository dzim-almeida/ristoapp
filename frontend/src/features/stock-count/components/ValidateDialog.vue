<script setup lang="ts">
// "Validar e baixar o estoque?" (F05n-a, F05n-b, F05n-c; Stock-Count 32 §10.2) and the pending that
// appeared at the validation (F06, kept for the server's answer). The purchases box is required, and
// nothing validates while a pending or a label not found is open; the body is built by the review.
// A reversed reading (D5) asks the admin password here, and nothing validates without it (revision 4).
import { ArrowRight, CircleCheck, RefreshCw, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDialog, BaseField, BasePasswordInput } from '@/shared/components'

import type { NewPending } from '../composables/useValidateExecution'
import type { Execution, ResultSummary } from '../types'
import { cutMoment, formatSigned, instantTime, localDay, NEW_PENDING_TEXTS, weekdayDay } from '../utils'

const {
  execution,
  summary,
  cutAt,
  unresolved = 0,
  classified = null,
  pending = false,
  error = null,
  refusedNames = [],
  newPendings = null,
  purchasesError = null,
  reversals = 0,
  passwordError = null,
} = defineProps<{
  execution: Execution
  summary: ResultSummary
  cutAt: string | null
  /** The pendings and the labels not found still open: the validation waits for them (F05n-a). */
  unresolved?: number
  /** "1 descartada · 2 saída sem leitura", when some label not found is already classified (F05n-c). */
  classified?: string | null
  pending?: boolean
  error?: string | null
  /** SURPLUS_WITHOUT_COST and COUNT_BALANCE_NEGATIVE: the items the API named. */
  refusedNames?: string[]
  /** VALIDATION_PENDINGS: the dialog turns into F06. */
  newPendings?: NewPending[] | null
  purchasesError?: string | null
  /** The used labels whose reading is reversed: the validation asks the admin password only then. */
  reversals?: number
  /** INVALID_PASSWORD: under the password field, which is cleared (nothing is written). */
  passwordError?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [purchasesAttested: boolean, password: string]; pendings: [] }>()

const attested = ref(false)
const password = ref('')
watch(open, (isOpen) => {
  if (!isOpen) return
  attested.value = false
  password.value = ''
})
// A wrong password goes away at once, as in the reversal of a count (ReverseCountDialog)
watch(
  () => passwordError,
  (message) => {
    if (message) password.value = ''
  },
)

const blocked = computed(() => unresolved > 0)
// Validating waits for the box, for the pendings and, when a reading is reversed, for the password
const canValidate = computed(() => attested.value && !blocked.value && (reversals === 0 || password.value.length > 0))
const cutText = computed(() => (cutAt ? `${weekdayDay(localDay(new Date(cutAt)))} · ${instantTime(cutAt)}` : '—'))
const rows = computed(() => [
  { key: 'cut', label: 'Corte', value: cutText.value },
  { key: 'items', label: 'Insumos contados', value: String(summary.items_counted) },
  { key: 'shortage', label: 'Faltas', value: summary.shortage_value === undefined ? '—' : formatSigned(summary.shortage_value, 'money') },
  { key: 'surplus', label: 'Sobras', value: summary.surplus_value === undefined ? '—' : formatSigned(summary.surplus_value, 'money') },
  ...(classified ? [{ key: 'classified', label: 'Não encontradas, classificadas', value: classified }] : []),
  { key: 'net', label: 'Diferença total', value: summary.net_value === undefined ? '—' : formatSigned(summary.net_value, 'money') },
])
const newTexts = computed(() =>
  (newPendings ?? []).map((entry) => {
    const texts = NEW_PENDING_TEXTS[entry.kind]
    return texts ? { title: texts.title(entry.name), text: texts.text } : { title: entry.name, text: '' }
  }),
)
const title = computed(() => (newPendings ? 'Apareceu uma pendência' : 'Validar e baixar o estoque?'))
const description = computed(() =>
  newPendings
    ? 'Algo mudou desde que você abriu a conferência. Resolva antes de validar; as outras resoluções continuam guardadas.'
    : `${execution.code} · ${summary.items_counted} insumos conferidos`,
)
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" :description="description" :dismissible="!pending">
    <div v-if="newPendings" data-part="new-pendings" class="flex flex-col gap-3">
      <ul class="flex flex-col gap-2">
        <li v-for="entry in newTexts" :key="entry.title" data-part="new-pending" class="flex items-start gap-3 rounded-xl border border-danger-border bg-danger-soft/40 p-3">
          <TriangleAlert class="mt-0.5 size-4 shrink-0 text-danger-text" aria-hidden="true" />
          <span class="flex flex-col">
            <span class="font-semibold text-text">{{ entry.title }}</span>
            <span v-if="entry.text" class="text-sm text-text-muted">{{ entry.text }}</span>
          </span>
        </li>
      </ul>
    </div>
    <div v-else class="flex flex-col gap-4">
      <section data-part="validate-summary" class="flex flex-col rounded-xl border border-border bg-surface-muted/40">
        <h3 class="border-b border-divider px-4 py-2 text-2xs font-semibold tracking-wide text-text-muted uppercase">O que vai ser gravado</h3>
        <dl class="divide-y divide-divider">
          <div v-for="row in rows" :key="row.key" :data-part="`validate-${row.key}`" class="flex items-center justify-between gap-3 px-4 py-2.5 text-sm">
            <dt class="text-text-muted">{{ row.label }}</dt>
            <dd class="font-semibold whitespace-nowrap text-text">{{ row.value }}</dd>
          </div>
        </dl>
      </section>
      <BaseAlert v-if="blocked" data-part="unresolved" tone="danger" :icon="TriangleAlert">
        <span class="font-semibold">{{ unresolved }} pendências sem resolver</span>
        <span class="block">Resolva todas para poder validar.</span>
        <template #actions>
          <BaseButton variant="secondary" size="sm" @click="emit('pendings')">Ver pendências</BaseButton>
        </template>
      </BaseAlert>
      <p v-else data-part="all-resolved" class="flex items-center gap-2 text-sm text-text-muted">
        <CircleCheck class="size-4 text-success-text" aria-hidden="true" />Todas as pendências estão resolvidas.
      </p>
      <BaseAlert tone="warning">
        <span class="font-semibold">A validação é definitiva.</span>
        A contagem grava todos os lançamentos de uma vez ou não grava nenhum. Depois de validada, ela não muda mais: para desfazer, é preciso estornar a contagem inteira.
      </BaseAlert>
      <div class="flex flex-col gap-1">
        <BaseCheckbox v-model="attested" data-part="purchases" :disabled="blocked" :error="purchasesError ?? undefined">
          Estou de acordo e confirmo que todas as compras da janela estão lançadas.
        </BaseCheckbox>
        <p data-part="window" class="text-xs text-text-muted">
          Janela: {{ cutAt ? `até ${cutMoment(cutAt)}` : 'até o corte' }}. Fica no histórico com seu nome e a hora.
        </p>
      </div>
      <BaseField v-if="reversals > 0" label="Sua senha" hint="A senha é pedida porque há estorno de leitura nesta conferência." :error="passwordError ?? undefined" required>
        <BasePasswordInput v-model="password" name="password" autocomplete="current-password" :invalid="!!passwordError" />
      </BaseField>
      <BaseAlert v-if="error" data-part="validate-error" tone="danger" live>
        {{ error }}
        <ul v-if="refusedNames.length > 0" data-part="refused-names" class="mt-1 list-disc pl-5">
          <li v-for="name in refusedNames" :key="name">{{ name }}</li>
        </ul>
        <template v-if="refusedNames.length === 0" #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" :disabled="!canValidate" @click="emit('confirm', attested, password)">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
    </div>
    <template #footer>
      <template v-if="newPendings">
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
        <BaseButton :trailing-icon="ArrowRight" @click="emit('pendings')">Ver pendências</BaseButton>
      </template>
      <template v-else>
        <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
        <BaseButton :loading="pending" :disabled="!canValidate" @click="emit('confirm', attested, password)">Validar e baixar</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
