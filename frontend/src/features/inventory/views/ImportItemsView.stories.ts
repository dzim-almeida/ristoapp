import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'
import { BaseTooltipProvider } from '@/shared/components'

import { importService, type ImportPreview } from '../import-service'
import ImportItemsView from './ImportItemsView.vue'

// Fictitious rows: one valid, one with a group the company does not have, one with a category outside the group
const PREVIEW: ImportPreview = {
  file_hash: 'story-hash',
  headers: ['Nome', 'Grupo', 'Categoria', 'Unidade'],
  mapping: { name: 'Nome', group: 'Grupo', category: 'Categoria', unit: 'Unidade' },
  missing: [],
  rows: [
    {
      line: 2,
      status: 'valid',
      values: { name: 'Peito de frango', group: 'Carnes e Aves', category: 'Aves', unit: 'kg' },
      original_group: 'CARNES',
      errors: [],
    },
    {
      line: 3,
      status: 'invalid',
      values: { name: 'Sal grosso', group: 'Mercearia', category: '', unit: 'kg' },
      errors: ['Cadastre o grupo «Mercearia» em Grupos para importar este insumo.'],
    },
    {
      line: 4,
      status: 'invalid',
      values: { name: 'Tomate', group: 'Hortifrúti', category: 'Laticínios', unit: 'kg' },
      errors: ['A categoria «Laticínios» não pertence ao grupo «Hortifrúti». Vincule-a em Grupos.'],
    },
  ],
}

function withSession(role: Role): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role, is_owner: false },
  })
}

/** "Abrir Grupos" and the way back to the overview need their routes in the Storybook router. */
function useRoutes(): void {
  const router = useRouter()
  for (const [path, name] of [
    ['/estoque', 'estoque-visao-geral'],
    ['/estoque/grupos', 'estoque-grupos'],
  ] as const) {
    if (!router.hasRoute(name)) router.addRoute({ path, name, component: { render: () => null } })
  }
}

const meta = {
  title: 'Inventory/ImportItemsView',
  component: ImportItemsView,
  parameters: {
    layout: 'padded',
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
} satisfies Meta<typeof ImportItemsView>

export default meta
type Story = StoryObj<typeof meta>

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

function screen(role: Role): Story {
  return {
    decorators: [
      () => {
        withSession(role)
        // No API in the story: the preview is always the same
        importService.preview = async () => PREVIEW
        return {
          components: { BaseTooltipProvider },
          setup: useRoutes,
          provide: { [VUE_QUERY_CLIENT]: new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } }) },
          template: '<BaseTooltipProvider><div class="mx-auto max-w-[1024px] bg-app-background p-8"><story /></div></BaseTooltipProvider>',
        }
      },
    ],
    // Drops a file on the dropzone, as the user would
    play: async ({ canvasElement }) => {
      const zone = canvasElement.querySelector<HTMLElement>('[data-part="dropzone"]')!
      const data = new DataTransfer()
      data.items.add(new File(['Nome;Grupo'], 'insumos.csv'))
      zone.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: data }))
      await sleep(300)
    },
  }
}

/** Inventory 49: the group error with the way to Grupos (admin) and the original name of the spreadsheet. */
export const GroupErrorRowAdmin = screen('admin')
/** The same rows to the stockist: the API text asks for an administrator and there is no link. */
export const GroupErrorRowStockist = screen('stockist')
