<script setup lang="ts">
import { onMounted, ref } from 'vue'
import axios from 'axios'

interface Item {
  id: string
  name: string
  unit: string
  current_quantity: number
}

const items = ref<Item[]>([])

onMounted(async () => {
  const response = await axios.get<Item[]>('/inventory/items')
  items.value = response.data
})
</script>

<template>
  <ul class="flex flex-col gap-2">
    <li v-for="item in items" :key="item.id" class="flex justify-between">
      <span>{{ item.name }}</span>
      <span class="text-[#E11D48]">{{ item.current_quantity }} {{ item.unit }}</span>
    </li>
  </ul>
</template>
