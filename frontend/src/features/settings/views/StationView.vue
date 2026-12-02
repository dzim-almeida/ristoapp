<script setup lang="ts">
import { useAuthStore } from '@/features/auth/store'

import DeviceStatusCard from '../components/DeviceStatusCard.vue'
import LabelTestCard from '../components/LabelTestCard.vue'
import { useDeviceStatus } from '../composables/useDeviceStatus'
import { useLastPrintTest } from '../composables/useLastPrintTest'

// Impressora e dispositivo (Settings 05 §4.2), for every role
const auth = useAuthStore()
const { lastTest, printTest, printing } = useLastPrintTest(() => auth.company?.trade_name ?? '')
const device = useDeviceStatus()
</script>

<template>
  <div class="flex flex-col gap-6">
    <LabelTestCard :last-test="lastTest" :printing="printing" @print="printTest" />
    <DeviceStatusCard :device="device" />
  </div>
</template>
