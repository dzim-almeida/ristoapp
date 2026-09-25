<script setup lang="ts">
defineSlots<{
  /** Side panel, only on wide screens (lg and up). */
  aside?(): unknown
  default(): unknown
}>()
</script>

<template>
  <!-- Two columns from 1024 px (landscape tablets); below, only the content.
       min-h-dvh: on phones 100vh includes the address bar and pushes the button out. -->
  <div class="min-h-dvh lg:grid lg:grid-cols-2">
    <aside class="hidden lg:block">
      <slot name="aside" />
    </aside>
    <main class="flex min-h-dvh flex-col items-center justify-center bg-background px-4 py-10 sm:px-6">
      <slot />
    </main>
  </div>
</template>
