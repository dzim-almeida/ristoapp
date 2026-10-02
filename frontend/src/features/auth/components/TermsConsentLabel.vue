<script setup lang="ts">
import { BaseLink } from '@/shared/components'

import { PRIVACY_URL, TERMS_URL } from '../constants'
</script>

<template>
  <span>
    <!-- Label of the terms acceptance, shared by the registration and the first-access
         password change (Spec 15 D8). New tab: in the same tab the user would lose the form -->
    Eu aceito expressamente os
    <BaseLink v-if="TERMS_URL" :href="TERMS_URL" variant="inline" size="sm" external>Termos de uso</BaseLink>
    <template v-else>Termos de uso</template>
    e a
    <BaseLink v-if="PRIVACY_URL" :href="PRIVACY_URL" variant="inline" size="sm" external>Política de privacidade</BaseLink>
    <template v-else>Política de privacidade</template>
    do RistoApp.
  </span>
</template>
