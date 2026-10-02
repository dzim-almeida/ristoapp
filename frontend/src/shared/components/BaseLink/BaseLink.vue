<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'

export type LinkVariant = 'primary' | 'muted' | 'inline' | 'subtle'
export type LinkSize = 'xs' | 'sm' | 'md'

// Exactly one of `to` (internal route) and `href` (address): passing both is a type error.
type Target = { to: RouteLocationRaw; href?: never } | { href: string; to?: never }

export type BaseLinkProps = Target & {
  variant?: LinkVariant
  size?: LinkSize
  /** Opens in a new tab. Defaults to true for another origin. */
  external?: boolean
}

// Destructured defaults (not withDefaults): withDefaults rebuilds the props type
// and collapses the union, so `to` + `href` would stop being a type error
// external = undefined keeps "auto" (Vue would cast an absent boolean prop to false)
const { to, href, variant = 'primary', size = 'md', external = undefined } = defineProps<BaseLinkProps>()

const variants: Record<LinkVariant, string> = {
  primary: 'font-semibold text-primary hover:underline',
  // Links inside running text are always underlined: color alone is not
  // perceived by everyone (UI-01 §10.7)
  muted: 'text-text-body underline hover:text-text',
  inline: 'text-primary underline hover:text-primary-hover',
  // Links outside running text, in secondary areas (footer). Links inside a
  // sentence keep using inline (UI-03 §10.6)
  subtle: 'text-text-muted hover:text-text hover:underline',
}

// xs: 12 px footer links (UI-03 revision 3)
const sizes: Record<LinkSize, string> = { xs: 'text-xs', sm: 'text-caption', md: 'text-sm' }

const isExternal = computed(() => {
  if (external !== undefined) return external
  if (!href) return false
  try {
    return new URL(href, window.location.href).origin !== window.location.origin
  } catch {
    return false
  }
})

const classes = computed(() => [
  'rounded-sm underline-offset-2 transition-colors',
  'focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none',
  variants[variant],
  sizes[size],
])
</script>

<template>
  <RouterLink v-if="to !== undefined" :to="to" :class="classes">
    <slot />
  </RouterLink>
  <a
    v-else
    :href="href"
    :class="classes"
    :target="isExternal ? '_blank' : undefined"
    :rel="isExternal ? 'noopener noreferrer' : undefined"
  >
    <slot />
    <span v-if="isExternal" class="sr-only">(abre em nova aba)</span>
  </a>
</template>
