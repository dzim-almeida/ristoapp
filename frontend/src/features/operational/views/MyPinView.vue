<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseAlert, BaseCard } from '@/shared/components'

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
  <div class="flex w-full max-w-xl flex-col gap-6">
    <!-- The title and the description come from the route, drawn by the settings layout (NAV-03 revision 2) -->
    <BaseAlert v-if="success" tone="success" live>{{ success }}</BaseAlert>

    <BaseCard>
      <MyPinForm :password-error="passwordError" :error="error" :pending="pending" :reset-key="resetKey" @save="onSave" />
    </BaseCard>
  </div>
</template>
