import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, PAIRING_ROUTE_NAME } from '../constants'
import { importResult, OVERLAP, postingDetail, preview, previewItems } from '../fixtures'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { Preview } from '../types'
import ReviewView from './ReviewView.vue'

function setup(answer: Preview) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  const draft = usePostingDraftStore(pinia)
  draft.setImport(importResult(), new File(['x'], 'curva.csv'))
  draft.setPeriod({ start: '2026-11-08', end: '2026-11-17' })
  // The story never calls the API: the review answers the scene
  salesService.previewPosting = async () => answer
  return new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
}

function useRoutes(): void {
  const router = useRouter()
  if (!router.hasRoute(NEW_POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: { render: () => null } })
  if (!router.hasRoute(PAIRING_ROUTE_NAME)) router.addRoute({ path: '/vendas/novo/pareamento', name: PAIRING_ROUTE_NAME, component: { render: () => null } })
}

const meta = {
  title: 'Sales/ReviewView',
  component: ReviewView,
  parameters: { layout: 'padded', a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } } },
} satisfies Meta<typeof ReviewView>

export default meta
type Story = StoryObj<typeof meta>

function screen(answer: () => Preview): Story {
  return {
    decorators: [
      () => ({
        components: { BaseTooltipProvider },
        setup: useRoutes,
        provide: { [VUE_QUERY_CLIENT]: setup(answer()) },
        template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }),
    ],
  }
}

/** The frame 653:327: problems first. */
export const ComProblemas = screen(() => preview())
/** Nothing wrong: opens on every item. */
export const SemProblemas = screen(() => preview({ items: [previewItems()[6]!, previewItems()[7]!] }))
/** Overlap, a reversed file and inactive recipes. */
export const ComAvisos = screen(() =>
  preview({
    overlaps: [{ ...OVERLAP, period_start: '2026-11-03', period_end: '2026-11-09' }],
    reversed_postings: [{ posting_id: postingDetail().id, code: 'VD-2026-005', confirmed_at: '2026-11-15T12:00:00-03:00', reversed_at: '2026-11-16T12:00:00-03:00' }],
    warnings: [
      { code: 'RECIPE_INACTIVE', name: 'Pizza Quatro Queijos G' },
      { code: 'RECIPE_INACTIVE', name: 'Executivo de Tilápia' },
    ],
  }),
)
