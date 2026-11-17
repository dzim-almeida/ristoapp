<script setup lang="ts">
import { Clock, Link2 } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { useMutation } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseField, BaseInput } from '@/shared/components'
import { DEVICE_HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import DeviceScreen from '../components/DeviceScreen.vue'
import { rememberDevice } from '../guard'
import { pairFormSchema, type PairFormValues } from '../schemas/pair.schema'
import { deviceService } from '../service'

const router = useRouter()

// One message for unknown, expired and used codes, no attempt counter (decision 4)
const INVALID_MESSAGE = 'Código inválido ou expirado. Confira os caracteres ou peça um novo código.'

const codeError = ref<string | null>(null)
const error = ref<string | null>(null)
const blockedUntil = ref<Date | null>(null)
const submitted = ref(false)

const mutation = useMutation({ mutationFn: (code: string) => deviceService.pair(code), gcTime: 0 })

const form = useForm({
  defaultValues: { code: '' } as PairFormValues,
  validators: { onChange: pairFormSchema, onSubmit: pairFormSchema },
  onSubmit: async ({ value }) => {
    const code = pairFormSchema.parse(value).code
    codeError.value = null
    error.value = null
    try {
      const device = await mutation.mutateAsync(code)
      rememberDevice({ ...device, status: 'active' })
      await router.replace({ name: DEVICE_HOME_ROUTE_NAME })
    } catch (caught) {
      const apiError = toApiError(caught)
      if (apiError.code === 'INVALID_PAIRING_CODE') codeError.value = INVALID_MESSAGE
      else if (apiError.code === 'PAIRING_BLOCKED' && apiError.fields.locked_until) blockedUntil.value = new Date(apiError.fields.locked_until)
      else error.value = apiError.message
    } finally {
      mutation.reset()
    }
  },
})

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState): string | undefined {
  if (codeError.value) return codeError.value
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

const unlockAt = computed(() =>
  blockedUntil.value ? blockedUntil.value.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '',
)

function onSubmit(): void {
  submitted.value = true
  void form.handleSubmit()
}

function tryAgain(): void {
  blockedUntil.value = null
  codeError.value = null
  submitted.value = false
  form.reset({ code: '' })
}
</script>

<template>
  <DeviceScreen v-if="blockedUntil" title="Pareamento bloqueado" :icon="Clock" tone="amber">
    <p class="text-center text-sm text-text-body" aria-live="polite">
      Muitas tentativas com código errado. Tente de novo a partir das <span class="font-semibold text-text">{{ unlockAt }}</span>.
    </p>
    <BaseButton variant="secondary" class="w-full" @click="tryAgain">Voltar ao pareamento</BaseButton>
  </DeviceScreen>

  <DeviceScreen v-else title="Parear este aparelho" :icon="Link2">
    <p class="text-center text-sm text-text-body">
      Peça ao administrador o código em <span class="font-semibold text-text">Configurações › Dispositivos operacionais</span>.
      Ele vale por 10 minutos.
    </p>
    <form novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <form.Field name="code">
        <template #default="{ field }">
          <BaseField label="Código de pareamento" :error="fieldError(field)" required>
            <BaseInput
              :model-value="field.state.value"
              name="code"
              autocomplete="one-time-code"
              autocapitalize="characters"
              spellcheck="false"
              placeholder="K7P-2M9"
              :maxlength="10"
              monospace
              class="text-center"
              @update:model-value="
                (value) => {
                  codeError = null
                  field.handleChange((value ?? '').toUpperCase())
                }
              "
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>
      <BaseButton type="submit" class="w-full" :loading="mutation.isPending.value">Parear</BaseButton>
    </form>
  </DeviceScreen>
</template>
