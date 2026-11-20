import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { NEW_POSTING_ROUTE_NAME, salesKeys, SALES_ROUTE_NAME } from '../constants'
import { importResult, OVERLAP, salesStatus } from '../fixtures'
import { usePostingDraftStore } from '../store'
import type { ImportResult, Overlap, PostingPeriod } from '../types'
import { addDays, localDay } from '../utils'
import NewPostingView from './NewPostingView.vue'

interface Scene {
  imported?: ImportResult
  period?: PostingPeriod
  overlaps?: Overlap[]
}

/** The period of the frame 644:2, moved to the days around today so the rules hold. */
function periodAround(): PostingPeriod {
  const today = localDay(new Date())
  return { start: addDays(today, -10), end: addDays(today, -1) }
}

function filledClient(scene: Scene): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(salesKeys.status, salesStatus({ posted_until: addDays(localDay(new Date()), -9) }))
  if (scene.period) client.setQueryData(salesKeys.periodCheck(scene.period), scene.overlaps ?? [])
  return client
}

function withDraft(scene: Scene): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos.andre@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
  const draft = usePostingDraftStore(pinia)
  if (scene.imported) draft.setImport(scene.imported, new File(['codigo;nome;quantidade'], scene.imported.file.name))
  draft.setPeriod(scene.period ?? null)
}

function useSalesRoutes(): void {
  const router = useRouter()
  if (!router.hasRoute(SALES_ROUTE_NAME)) router.addRoute({ path: '/vendas', name: SALES_ROUTE_NAME, component: { render: () => null } })
  if (!router.hasRoute(NEW_POSTING_ROUTE_NAME)) router.addRoute({ path: '/vendas/novo', name: NEW_POSTING_ROUTE_NAME, component: { render: () => null } })
}

const meta = {
  title: 'Sales/NewPostingView',
  component: NewPostingView,
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof NewPostingView>

export default meta
type Story = StoryObj<typeof meta>

function screen(scene: () => Scene): Story {
  return {
    decorators: [
      () => {
        const current = scene()
        withDraft(current)
        return {
          components: { BaseTooltipProvider },
          setup: useSalesRoutes,
          provide: { [VUE_QUERY_CLIENT]: filledClient(current) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
  }
}

/** Before the file: the drop area. */
export const Vazio = screen(() => ({}))
/** The sample read, with the columns detected and the suggested period. */
export const Lido = screen(() => ({ imported: importResult(), period: periodAround() }))
/** The period shares days with a posting (frame 644:2). */
export const ComAviso = screen(() => ({
  imported: importResult(),
  period: periodAround(),
  overlaps: [{ ...OVERLAP, period_start: addDays(periodAround().start, -5), period_end: addDays(periodAround().start, 1) }],
}))
/** A period past tomorrow: the rule on the field. */
export const Erro = screen(() => {
  const today = localDay(new Date())
  return { imported: importResult(), period: { start: addDays(today, -3), end: addDays(today, 5) } }
})
