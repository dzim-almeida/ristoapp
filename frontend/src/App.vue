<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import SessionOfflineNotice from '@/features/auth/components/SessionOfflineNotice.vue'
import SessionSplash from '@/features/auth/components/SessionSplash.vue'
import { useAuthStore } from '@/features/auth/store'
import LabelReadingHost from '@/features/inventory/components/LabelReadingHost.vue'
import DeviceLabelReadingHost from '@/features/inventory/device/DeviceLabelReadingHost.vue'
import DeclaredLossHost from '@/features/movements/components/DeclaredLossHost.vue'
import DeviceDeclaredLossHost from '@/features/movements/device/DeviceDeclaredLossHost.vue'
import { BaseTooltipProvider } from '@/shared/components'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
// The shared device checks no user session (operational decision 34): no splash nor offline notice there
const deviceArea = computed(() => route.matched.some((record) => record.meta.device))

// A single-page app does not reload between screens: screen readers hear the new title here
const announcement = ref('')
const removeAfterEach = router.afterEach(() => {
  announcement.value = ''
  requestAnimationFrame(() => (announcement.value = document.title))
})
onUnmounted(removeAfterEach)

/** The notice stays (button loading) until the retry decides where the user goes. */
const retrying = ref(false)

async function retry(): Promise<void> {
  if (retrying.value) return
  retrying.value = true
  try {
    await auth.bootstrap()
    if (!auth.bootstrapError) {
      // force: the route is the current one, and the guard must run again now
      // that the session is known (e.g. no session → login)
      await router.replace({ path: route.path, query: route.query, hash: route.hash, force: true })
    }
  } finally {
    retrying.value = false
  }
}
</script>

<template>
  <SessionOfflineNotice
    v-if="!deviceArea && (auth.bootstrapError === 'offline' || retrying)"
    :retrying="retrying"
    @retry="retry"
  />
  <SessionSplash v-else-if="!deviceArea && auth.status === 'unknown'" />
  <RouterView v-else />
  <!-- The hosts sit outside the MainLayout and its tooltip provider: the close button of their
       dialogs has a tooltip, so they bring their own (Production 21 Revisão 5) -->
  <BaseTooltipProvider v-if="!deviceArea && auth.isAuthenticated">
    <!-- The declared loss dialog, asked by Estoque and Minhas movimentações (Transactions 20 §6.1) -->
    <DeclaredLossHost />
    <!-- The label reading dialog, asked by Produções and Minhas movimentações (Inventory 32 §12.1) -->
    <LabelReadingHost />
  </BaseTooltipProvider>
  <!-- The same bridges on the shared device, with the PIN at the end (Operational 10 §11.1, §11.6) -->
  <BaseTooltipProvider v-if="deviceArea">
    <DeviceDeclaredLossHost />
    <DeviceLabelReadingHost />
  </BaseTooltipProvider>

  <p class="sr-only" aria-live="polite">{{ announcement }}</p>
</template>
