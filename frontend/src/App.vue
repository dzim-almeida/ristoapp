<script setup lang="ts">
import { onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import SessionOfflineNotice from '@/features/auth/components/SessionOfflineNotice.vue'
import SessionSplash from '@/features/auth/components/SessionSplash.vue'
import { useAuthStore } from '@/features/auth/store'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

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
    v-if="auth.bootstrapError === 'offline' || retrying"
    :retrying="retrying"
    @retry="retry"
  />
  <SessionSplash v-else-if="auth.status === 'unknown'" />
  <RouterView v-else />

  <p class="sr-only" aria-live="polite">{{ announcement }}</p>
</template>
