import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { Item } from '../types'
import AddItemView from './AddItemView.vue'

const CATEGORIES = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Hortifrúti' },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Secos' },
]

/** A query client already holding the options: the story never calls the API for them. */
function filledClient(): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(inventoryKeys.categoryOptions, CATEGORIES)
  return client
}

/** "Voltar para Visão Geral" and the success dialog go to the overview: the Storybook router needs the route. */
function useOverviewRoute(): void {
  const router = useRouter()
  if (!router.hasRoute('estoque-visao-geral')) {
    router.addRoute({ path: '/estoque', name: 'estoque-visao-geral', component: { render: () => null } })
  }
}

function withSession(): void {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).setSession({
    access_token: 'story',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Rafael Souza', email: 'rafael.souza@seurestaurante.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin' },
  })
}

const meta = {
  title: 'Inventory/AddItemView',
  component: AddItemView,
  parameters: {
    layout: 'padded',
    // Dialogs and select menus are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    () => {
      withSession()
      // No API in the story: the similar names are always none and the save always works
      inventoryService.findSimilarItems = async () => []
      inventoryService.createItem = async () => ({ name: 'Milho em conserva' }) as Item
      return {
        components: { BaseTooltipProvider },
        setup: () => {
          useOverviewRoute()
          return {}
        },
        provide: { [VUE_QUERY_CLIENT]: filledClient() },
        template: '<BaseTooltipProvider><div class="bg-app-background p-8"><story /></div></BaseTooltipProvider>',
      }
    },
  ],
} satisfies Meta<typeof AddItemView>

export default meta
type Story = StoryObj<typeof meta>

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

function typeInto(root: HTMLElement, name: string, text: string): void {
  const input = root.querySelector<HTMLInputElement>(`[name="${name}"]`)!
  input.focus()
  input.value = text
  input.dispatchEvent(new Event('input', { bubbles: true }))
  input.dispatchEvent(new Event('blur'))
}

/** Opens the select of a field (Reka listens to pointerdown) and picks the option by text. */
async function choose(root: HTMLElement, field: string, option: string): Promise<void> {
  const trigger = root.querySelector<HTMLElement>(`[data-field="${field}"] button`)!
  trigger.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await sleep(150)
  const target = [...document.querySelectorAll<HTMLElement>('[role="option"]')].find((node) => node.textContent?.trim() === option)
  target?.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  target?.click()
  await sleep(150)
  // A synthetic pick may leave the menu open: Escape closes it without changing the value
  document.querySelector('[role="listbox"]')?.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
  await sleep(100)
}

/** The example of Inventory 02 §4.2: Lata 1,2 kg, 10 latas for R$ 129,00. */
async function fillMilho(root: HTMLElement): Promise<void> {
  typeInto(root, 'name', 'Milho em conserva')
  await choose(root, 'categoryId', 'Secos')
  await choose(root, 'unit', 'Quilograma (kg)')
  const add = [...root.querySelectorAll('button')].find((button) => button.textContent?.includes('Adicionar embalagem'))!
  add.click()
  await sleep(100)
  typeInto(root, 'packages[0].name', 'Lata')
  typeInto(root, 'packages[0].factorQuantity', '1,2')
  await sleep(100)
  await choose(root, 'initialUnit', 'Lata')
  typeInto(root, 'initialQuantity', '10')
  typeInto(root, 'initialCost', '129')
  typeInto(root, 'minStock', '5')
  typeInto(root, 'maxStock', '30')
  await sleep(200)
}

export const Empty: Story = {}

export const WithErrors: Story = {
  play: async ({ canvasElement }) => {
    canvasElement.querySelector('form')!.requestSubmit()
    await sleep(200)
  },
}

export const FilledWithPackages: Story = {
  play: async ({ canvasElement }) => fillMilho(canvasElement),
}

export const SuccessDialog: Story = {
  play: async ({ canvasElement }) => {
    await fillMilho(canvasElement)
    canvasElement.querySelector('form')!.requestSubmit()
    await sleep(300)
  },
}
