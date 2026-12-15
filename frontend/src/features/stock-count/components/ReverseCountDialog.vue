<script setup lang="ts">
// "Estornar a contagem {código}?" (F08) and the refusal with the list (F09; Stock-Count 20 §9.3).
import { ArrowRight, CircleAlert, TriangleAlert, Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'

import type { ReversalRefusal, RefusalCode } from '../composables/useReverseExecution'
import { LOTS_ROUTE_NAME, OVERVIEW_ROUTE_NAME, REASON_MAX } from '../constants'
import { reverseCountSchema, type ReverseCountBody } from '../schemas/review-actions.schema'
import type { ExecutionListEntry } from '../types'
import { formatDate, instantTime } from '../utils'

const {
  execution,
  name,
  lines = null,
  pending = false,
  error = null,
  passwordError = null,
  refusal = null,
} = defineProps<{
  execution: Pick<ExecutionListEntry, 'code' | 'validated_at'>
  /** The name of the count ("Bebidas e Bar"). */
  name: string
  /** The lines the validation wrote (event `validated`); null when the trail is not at hand. */
  lines?: number | null
  pending?: boolean
  error?: string | null
  passwordError?: string | null
  refusal?: ReversalRefusal | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [body: ReverseCountBody] }>()

const reason = ref('')
const password = ref('')
const errors = ref<{ reason?: string; password?: string }>({})
// The password never stays between openings
watch(open, () => {
  reason.value = ''
  password.value = ''
  errors.value = {}
})
// A wrong password goes away at once (as the reversal of a movement)
watch(
  () => passwordError,
  (message) => {
    if (message) password.value = ''
  },
)

const subtitle = computed(() =>
  execution.validated_at ? `${name} · validada em ${formatDate(execution.validated_at).slice(0, 5)} às ${instantTime(execution.validated_at)}` : name,
)
const warning = computed(() =>
  lines === null
    ? 'As linhas da contagem são estornadas.'
    : `${lines} ${lines === 1 ? 'linha é estornada' : 'linhas são estornadas'}.`,
)

function confirm(): void {
  const parsed = reverseCountSchema.safeParse({ reason: reason.value, password: password.value })
  if (!parsed.success) {
    const next: { reason?: string; password?: string } = {}
    for (const issue of parsed.error.issues) {
      const field = issue.path[0] as 'reason' | 'password'
      next[field] ??= issue.message
    }
    errors.value = next
    return
  }
  errors.value = {}
  emit('confirm', parsed.data)
}

// --- F09 ------------------------------------------------------------------------------------------
const router = useRouter()
const REFUSAL_TITLES: Record<RefusalCode, string> = {
  COUNT_SUPERSEDED: 'Há uma contagem posterior destes insumos',
  COUNT_REVERSAL_LABELS: 'Etiqueta devolvida pela contagem já saiu de novo',
  COUNT_REVERSAL_BALANCE: 'Desfazer a contagem deixaria o estoque negativo',
}
const REFUSAL_HINTS: Record<RefusalCode, string> = {
  COUNT_SUPERSEDED: 'Estorne a contagem posterior antes.',
  COUNT_REVERSAL_LABELS: 'Estas etiquetas já foram lidas ou descartadas depois da validação.',
  COUNT_REVERSAL_BALANCE: 'O saldo destes insumos ficaria abaixo de zero.',
}
/** D3: a link when the text carries a code the screens can search ("CT-0032", "L-0231"). */
function linkOf(line: string): { text: string; to: { name: string; query: Record<string, string> } } | null {
  const count = line.match(/\bCT-\d+\b/)?.[0]
  if (count && router.hasRoute(OVERVIEW_ROUTE_NAME)) return { text: `Ver ${count}`, to: { name: OVERVIEW_ROUTE_NAME, query: { busca: count } } }
  const lot = line.match(/\bL-\d+\b/)?.[0]
  if (lot && router.hasRoute(LOTS_ROUTE_NAME)) return { text: 'Ver lote', to: { name: LOTS_ROUTE_NAME, query: { busca: lot } } }
  return null
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="refusal ? 'Não é possível estornar' : `Estornar a contagem ${execution.code}?`"
    :description="refusal ? 'Nada foi desfeito.' : subtitle"
    :icon="refusal ? CircleAlert : Undo2"
    :dismissible="!pending"
  >
    <div v-if="refusal" data-part="reversal-refusal" class="flex flex-col gap-3">
      <section class="flex flex-col gap-2 rounded-xl border border-danger-border bg-danger-soft/40 p-4">
        <h3 data-part="refusal-title" class="font-semibold text-text">{{ REFUSAL_TITLES[refusal.code] }}</h3>
        <p class="text-sm text-text-muted">{{ REFUSAL_HINTS[refusal.code] }}</p>
        <ul class="flex flex-col gap-1.5">
          <li v-for="line in refusal.lines" :key="line" data-part="refusal-line" class="flex items-center justify-between gap-3 text-sm">
            <span class="font-medium text-text">{{ line }}</span>
            <RouterLink
              v-if="linkOf(line)"
              :to="linkOf(line)!.to"
              class="inline-flex items-center gap-1 text-xs font-semibold whitespace-nowrap text-info hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >
              {{ linkOf(line)!.text }} <ArrowRight class="size-3.5" aria-hidden="true" />
            </RouterLink>
          </li>
        </ul>
      </section>
    </div>
    <div v-else class="flex flex-col gap-4">
      <BaseAlert data-part="reversal-warning" tone="warning" :icon="TriangleAlert" title="A contagem inteira é desfeita">
        {{ warning }} A etiqueta que a contagem baixou volta a "Guardada", e a que ela devolveu volta a "Usada". O CMV das duas semanas vizinhas vira uma
        janela só.
      </BaseAlert>
      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errors.reason" required>
        <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!errors.reason" @update:model-value="errors.reason = undefined" />
      </BaseField>
      <BaseField label="Sua senha" :error="errors.password ?? passwordError ?? undefined" required>
        <BasePasswordInput v-model="password" name="password" autocomplete="current-password" :invalid="!!(errors.password ?? passwordError)" @update:model-value="errors.password = undefined" />
      </BaseField>
      <p class="text-xs text-text-muted">Para corrigir só um insumo sem estornar, use a contagem corretiva.</p>
      <BaseAlert v-if="error" data-part="reversal-error" tone="danger" live>{{ error }}</BaseAlert>
    </div>
    <template #footer>
      <BaseButton v-if="refusal" @click="open = false">Entendi</BaseButton>
      <template v-else>
        <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
        <BaseButton :loading="pending" @click="confirm">Estornar contagem</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
