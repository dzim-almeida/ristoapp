import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { QueryClient, VUE_QUERY_CLIENT } from '@tanstack/vue-query'
import { createPinia, setActivePinia } from 'pinia'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { inventoryKeys } from '../constants'
import { inventoryService } from '../service'
import type { GroupDetail, Item } from '../types'
import AddItemView from './AddItemView.vue'

const CATEGORIES = [
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d71', name: 'Hortifrúti' },
  { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d72', name: 'Secos' },
]

const MERCEARIA = { id: '9b2f1c3a-5d4e-4f60-8a71-0c2d3e4f5a6b', name: 'Mercearia', is_system: false }
const CARNES = { id: '5a1e2d3c-4b5a-4c6d-8e7f-1a2b3c4d5e6f', name: 'Carnes e Aves', is_system: false }

function groupDetail(group: typeof MERCEARIA, categories: typeof CATEGORIES): GroupDetail {
  return {
    ...group,
    counts_in_cmv: true,
    category_count: categories.length,
    item_count: 0,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    categories: categories.map((category) => ({ ...category, is_active: true, item_count: 0 })),
  }
}

/** A query client already holding the options: the story never calls the API for them. */
function filledClient(groups: (typeof MERCEARIA)[] = [MERCEARIA, CARNES]): QueryClient {
  const client = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity, retry: false } } })
  client.setQueryData(inventoryKeys.groupOptions, groups)
  client.setQueryData(inventoryKeys.group(MERCEARIA.id), groupDetail(MERCEARIA, CATEGORIES))
  // A group with no category: the field says where to register them
  client.setQueryData(inventoryKeys.group(CARNES.id), groupDetail(CARNES, []))
  return client
}

/** "Voltar para Estoque" and the success dialog go to the overview: the Storybook router needs the route. */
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
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Trattoria', role: 'admin', is_owner: false },
  })
}

// The groups of the company come from the story itself (`parameters.groups`)
const meta = {
  title: 'Inventory/AddItemView',
  component: AddItemView,
  parameters: {
    layout: 'padded',
    // Dialogs and select menus are teleported to <body>
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  decorators: [
    (_story, context) => {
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
        provide: { [VUE_QUERY_CLIENT]: filledClient(context.parameters.groups) },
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
  await choose(root, 'groupId', 'Mercearia')
  await choose(root, 'categoryId', 'Secos')
  await choose(root, 'unit', 'Quilograma (kg)')
  const add = [...root.querySelectorAll('button')].find((button) => button.textContent?.includes('Adicionar fardo'))!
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

/** Inventory 49 §8.1: a single group is chosen by itself and the category already lists its categories. */
export const OneGroup: Story = { parameters: { groups: [MERCEARIA] } }

/** Inventory 49 §8.3: no group, no item. The admin sees the way to Grupos. */
export const NoGroups: Story = { parameters: { groups: [] } }

/** Inventory 49 §8.2: changing the group takes out a category that does not belong to the new one. */
export const CategoryClearedByGroupChange: Story = {
  play: async ({ canvasElement }) => {
    await choose(canvasElement, 'groupId', 'Mercearia')
    await choose(canvasElement, 'categoryId', 'Secos')
    await choose(canvasElement, 'groupId', 'Carnes e Aves')
  },
}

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
