import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { userEvent, within } from 'storybook/test'
import { onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { ADD_ITEM_ROUTE_NAME, INVENTORY_ITEM_ROUTE_NAME } from '../constants'
import { recipeImportService } from '../import-service'
import type { ImportDish, RecipeImportPreview, RecipeImportResult } from '../types'
import { PREVIEW, RESULT } from './import-recipes.fixture'
import ImportRecipesView from './ImportRecipesView.vue'

interface Answers {
  preview?: () => Promise<RecipeImportPreview>
  confirm?: () => Promise<RecipeImportResult>
}

const forever = <T>() => new Promise<T>(() => {})
const refuse = <T>(status: number, code: string, message: string) => (): Promise<T> => Promise.reject(new ApiError(status, code, message))

/** The story never calls the API: the service answers what the story says. */
function useAnswers({ preview = () => Promise.resolve(PREVIEW), confirm = () => Promise.resolve(RESULT) }: Answers): void {
  const original = { ...recipeImportService }
  Object.assign(recipeImportService, { template: () => Promise.resolve(new Blob()), preview, confirm })
  onBeforeUnmount(() => Object.assign(recipeImportService, original))
}

function withSession(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

function useRoutes(): void {
  const router = useRouter()
  const page = { render: () => null }
  for (const name of ['fichas-tecnicas-visao-geral', 'fichas-tecnicas-categorias', ADD_ITEM_ROUTE_NAME]) {
    if (!router.hasRoute(name)) router.addRoute({ path: `/${name}`, name, component: page })
  }
  if (!router.hasRoute('ficha-tecnica')) router.addRoute({ path: '/ficha/:recipeId', name: 'ficha-tecnica', component: page })
  if (!router.hasRoute(INVENTORY_ITEM_ROUTE_NAME)) {
    router.addRoute({ path: '/insumo/:itemId', name: INVENTORY_ITEM_ROUTE_NAME, component: page })
  }
}

const meta: Meta<Answers> = {
  title: 'Recipes/ImportRecipesView',
  render: (args) => ({
    components: { ImportRecipesView, BaseTooltipProvider },
    setup() {
      withSession()
      useRoutes()
      useAnswers(args)
      return {}
    },
    provide: { [VUE_QUERY_CLIENT]: new QueryClient() },
    template: '<BaseTooltipProvider><div class="mx-auto max-w-5xl p-4 sm:p-8"><ImportRecipesView /></div></BaseTooltipProvider>',
  }),
}
export default meta

type Story = StoryObj<Answers>
type Canvas = ReturnType<typeof within>

async function send(canvasElement: HTMLElement): Promise<Canvas> {
  const input = canvasElement.querySelector<HTMLInputElement>('input[type="file"]')!
  await userEvent.upload(input, new File([new Uint8Array(86_000)], 'fichas-cantina-dezembro.xlsx'))
  return within(canvasElement)
}
const sent: Story['play'] = async ({ canvasElement }) => {
  await send(canvasElement)
}
async function preview(canvasElement: HTMLElement): Promise<Canvas> {
  const canvas = await send(canvasElement)
  await canvas.findByText('Conferência das fichas')
  return canvas
}
async function save(canvasElement: HTMLElement): Promise<void> {
  const canvas = await preview(canvasElement)
  await userEvent.click(canvas.getByRole('button', { name: 'Cadastrar 8 fichas' }))
  const dialog = await within(document.body).findByRole('alertdialog')
  await userEvent.click(within(dialog).getByRole('button', { name: 'Cadastrar 8 fichas' }))
}

/** Importação 01. */
export const Upload: Story = {}

/** Importação 02, with the production that has errors open. */
export const PreviewProductions: Story = {
  play: async ({ canvasElement }) => {
    const canvas = await preview(canvasElement)
    await userEvent.click(canvas.getByRole('button', { name: 'Ver detalhes de Pesto Genovês' }))
  },
}

/** Importação 03, with the dish divided by 8 open. */
export const PreviewDishes: Story = {
  play: async ({ canvasElement }) => {
    const canvas = await preview(canvasElement)
    await userEvent.click(canvas.getByRole('radio', { name: 'Pratos (8)' }))
    await userEvent.click(await canvas.findByRole('button', { name: 'Ver detalhes de Lasanha da Casa' }))
  },
}

/** Lines of the file that belong to no recipe (without a frame). */
export const UnassignedLines: Story = {
  args: {
    preview: () =>
      Promise.resolve({
        ...PREVIEW,
        unassigned: [
          {
            sheet: 'Insumos',
            lines: [40],
            field: 'Ficha',
            message: '“Lazanha da Casa” não está nas abas Preparos nem Pratos. Esta linha não entra em nenhuma ficha.',
          },
        ],
      }),
  },
  play: sent,
}

/** Importação 05. */
export const Confirmation: Story = {
  play: async ({ canvasElement }) => {
    const canvas = await preview(canvasElement)
    await userEvent.click(canvas.getByRole('button', { name: 'Cadastrar 8 fichas' }))
  },
}

/** Importação 06. */
export const Result: Story = { play: async ({ canvasElement }) => save(canvasElement) }

// --- Importação 07 -----------------------------------------------------------------------------------

export const Reading: Story = { args: { preview: forever<RecipeImportPreview> }, play: sent }

export const OldTemplate: Story = {
  args: { preview: refuse(422, 'IMPORT_TEMPLATE_INVALID', 'Este arquivo não está no modelo atual.') },
  play: sent,
}

export const AboveTheLimit: Story = {
  args: { preview: refuse(422, 'IMPORT_TOO_MANY_RECIPES', 'O arquivo tem 240 fichas e o limite é 200. Divida em dois arquivos.') },
  play: sent,
}

export const EmptyFile: Story = {
  args: { preview: refuse(422, 'IMPORT_EMPTY', 'Nenhuma ficha preenchida nas abas Preparos e Pratos.') },
  play: sent,
}

export const NothingReady: Story = {
  args: {
    preview: () =>
      Promise.resolve({ ...PREVIEW, productions: [PREVIEW.productions[3]!], dishes: PREVIEW.dishes.filter((dish: ImportDish) => dish.status === 'error') }),
  },
  play: sent,
}

export const UnmarkedTogether: Story = {
  play: async ({ canvasElement }) => {
    const canvas = await preview(canvasElement)
    await userEvent.click(canvas.getByRole('checkbox', { name: 'Marcar Massa Fresca de Ovos' }))
  },
}

export const Saving: Story = {
  args: { confirm: forever<RecipeImportResult> },
  play: async ({ canvasElement }) => save(canvasElement),
}

export const SomethingChanged: Story = {
  args: { confirm: refuse(409, 'IMPORT_CHANGED', 'Os cadastros mudaram desde a conferência.') },
  play: async ({ canvasElement }) => save(canvasElement),
}

export const NoAnswer: Story = {
  args: { confirm: refuse(0, 'NETWORK_ERROR', 'Não foi possível conectar ao servidor.') },
  play: async ({ canvasElement }) => save(canvasElement),
}

export const SaveFailed: Story = {
  args: { confirm: refuse(500, 'INTERNAL_ERROR', 'Ocorreu um erro inesperado.') },
  play: async ({ canvasElement }) => save(canvasElement),
}
