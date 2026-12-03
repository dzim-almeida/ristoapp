<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import SessionOfflineNotice from '@/features/auth/components/SessionOfflineNotice.vue'
import SessionSplash from '@/features/auth/components/SessionSplash.vue'
import { useAuthStore } from '@/features/auth/store'
import DeclaredLossHost from '@/features/movements/components/DeclaredLossHost.vue'
import StockAdjustmentHost from '@/features/movements/components/StockAdjustmentHost.vue'
import LabelReadingHost from '@/features/inventory/components/LabelReadingHost.vue'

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
  <!-- The movements panel that other screens open in place (bridge of shared/composables, Stock-Count 14 §6.3) -->
  <StockAdjustmentHost v-if="!deviceArea && auth.isAuthenticated" />
  <!-- The declared loss dialog, asked by Estoque and Minhas movimentações (Transactions 20 §6.1) -->
  <DeclaredLossHost v-if="!deviceArea && auth.isAuthenticated" />
  <!-- The label reading dialog, asked by Produções and Minhas movimentações (Inventory 32 §12.1) -->
  <LabelReadingHost v-if="!deviceArea && auth.isAuthenticated" />

  <p class="sr-only" aria-live="polite">{{ announcement }}</p>
</template>
