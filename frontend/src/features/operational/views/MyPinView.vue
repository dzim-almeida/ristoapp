<script setup lang="ts">
import { KeyRound } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseCard, BaseIconTile } from '@/shared/components'

import MyPinForm from '../components/MyPinForm.vue'
import { useMyPin } from '../composables/useMyPin'
import type { MyPinFormValues } from '../schemas/my-pin.schema'

const { save, pending, passwordError, error, done } = useMyPin()
const resetKey = ref(0)

const success = computed(() =>
  done.value ? (done.value.unlocked ? 'PIN atualizado, e o bloqueio foi removido.' : 'PIN atualizado.') : null,
)

async function onSave(values: MyPinFormValues): Promise<void> {
  if (await save(values.password, values.pin)) resetKey.value += 1
}
</script>

<template>
  <section aria-labelledby="my-pin-title" class="mx-auto flex w-full max-w-xl flex-col gap-6">
    <header class="flex items-start gap-4">
      <BaseIconTile :icon="KeyRound" tone="brand" />
      <div>
        <h1 id="my-pin-title" class="text-2xl font-bold tracking-tight text-text">Meu PIN</h1>
        <p class="mt-1 text-sm text-text-muted">
          Use o PIN para confirmar as ações no aparelho da cozinha. Para cadastrar ou trocar, confirme a senha da sua conta.
        </p>
      </div>
    </header>

    <BaseAlert v-if="success" floating tone="success" live>{{ success }}</BaseAlert>

    <BaseCard>
      <MyPinForm :password-error="passwordError" :error="error" :pending="pending" :reset-key="resetKey" @save="onSave" />
    </BaseCard>
  </section>
</template>
