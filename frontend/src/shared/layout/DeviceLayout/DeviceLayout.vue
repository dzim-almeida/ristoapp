<script setup lang="ts">
import { provide } from 'vue'

import MainLayout from '../MainLayout/MainLayout.vue'
import { DEVICE_HOME_ROUTE_NAME } from '../MainLayout/navigation'
import { NAVIGATION_SCOPE } from '../MainLayout/useNavigation'

// The shell of the shared device (UI 13): the MainLayout itself, scoped to the device routes,
// with the device card instead of a person and no account menu (operational decisions 34, 41)
provide(NAVIGATION_SCOPE, { device: true, homeName: DEVICE_HOME_ROUTE_NAME })
</script>

<template>
  <MainLayout />
</template>
