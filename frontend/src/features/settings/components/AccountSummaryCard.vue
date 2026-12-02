<script setup lang="ts">
import { RouterLink, useRouter } from 'vue-router'

import { BaseAvatar, BaseBadge, BaseButton, BaseSkeleton } from '@/shared/components'

const props = defineProps<{
  loading: boolean
  name: string
  /** Role in Portuguese ("Administrador"). */
  role: string | null
  restaurant: string
  /** Null when /auth/me failed: the session has no e-mail to trust (§4). */
  email: string | null
  /** Route of Meu Perfil. */
  profileRoute: string
}>()

const router = useRouter()

// The whole card opens Meu Perfil (decision 6). A mouse click anywhere is a shortcut; the
// keyboard reaches the button, the only focusable element (a link around a button is invalid)
function open(): void {
  void router.push({ name: props.profileRoute })
}
</script>

<template>
  <div
    data-part="account-summary"
    class="flex cursor-pointer flex-col gap-4 rounded-xl border border-border bg-surface p-5 transition-colors hover:border-border-strong sm:flex-row sm:items-center"
    @click="open"
  >
    <template v-if="loading">
      <BaseSkeleton shape="circle" class="size-10" />
      <div class="flex flex-1 flex-col gap-2">
        <BaseSkeleton class="h-5 w-48" />
        <BaseSkeleton class="h-4 w-72" />
      </div>
    </template>
    <template v-else>
      <BaseAvatar size="md" :name="name" />
      <div class="flex min-w-0 flex-1 flex-col gap-1">
        <p class="truncate text-lg font-semibold text-text">{{ name }}</p>
        <p class="flex flex-wrap items-center gap-2 text-xs text-text-muted">
          <BaseBadge v-if="role" tone="brand">{{ role }}</BaseBadge>
          <span>{{ email ? `${restaurant} · ${email}` : restaurant }}</span>
        </p>
      </div>
    </template>
    <RouterLink v-slot="{ navigate }" :to="{ name: profileRoute }" custom>
      <BaseButton variant="secondary" class="w-full sm:w-auto" @click.stop="navigate">Ver meu perfil</BaseButton>
    </RouterLink>
  </div>
</template>
