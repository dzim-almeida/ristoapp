<script setup lang="ts">
import { DropdownMenuLabel } from 'reka-ui'

import { menuLabelClasses } from './menu-styles'
</script>

<template>
  <DropdownMenuLabel :class="menuLabelClasses">
    <slot />
  </DropdownMenuLabel>
</template>
