import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h, reactive } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { LOTS_ROUTE_NAME } from '../constants'
import { testRouter } from '../test-support/test-utils'
import ReverseCountDialog from './ReverseCountDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed: unknown[] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  confirmed = []
  document.body.innerHTML = ''
})

const EXECUTION = { code: 'CT-0031', validated_at: '2026-11-25T14:30:00Z' }

async function open(initial: Record<string, unknown> = {}) {
  const props = reactive({ ...initial })
  const router = testRouter()
  router.addRoute({ path: '/producao/lotes', name: LOTS_ROUTE_NAME, component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ReverseCountDialog, { open: true, execution: EXECUTION, name: 'Bebidas e Bar', onConfirm: (body: unknown) => confirmed.push(body), ...props }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return props
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const part = (name: string) => dialog().querySelector<HTMLElement>(`[data-part="${name}"]`)
const button = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!
async function type(selector: string, value: string) {
  const field = dialog().querySelector<HTMLInputElement | HTMLTextAreaElement>(selector)!
  field.value = value
  field.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('ReverseCountDialog', () => {
  it('shows frame F08 with the lines of the validation, and asks the reason and the password', async () => {
    // Stock-Count 20 · case 6
    await open({ lines: 18 })
    expect(dialog().textContent).toContain('Estornar a contagem CT-0031?')
    expect(dialog().textContent).toContain('Bebidas e Bar · validada em 25/11 às 11:30')
    expect(part('reversal-warning')!.textContent).toContain('A contagem inteira é desfeita')
    expect(part('reversal-warning')!.textContent).toContain('18 linhas são estornadas.')

    button('Estornar contagem').click()
    await flushPromises()
    expect(confirmed).toEqual([])
    expect(dialog().textContent).toContain('Escreva ao menos 10 caracteres.')
    expect(dialog().textContent).toContain('Informe a sua senha.')

    await type('textarea', '  Contagem feita no depósito errado.  ')
    await type('input[name="password"]', 'senha-ficticia')
    button('Estornar contagem').click()
    await flushPromises()
    expect(confirmed).toEqual([{ reason: 'Contagem feita no depósito errado.', password: 'senha-ficticia' }])
  })

  it('says the lines are undone when the trail is not at hand, clears a wrong password and shows the error', async () => {
    // Stock-Count 20 · case 6
    const props = await open()
    expect(part('reversal-warning')!.textContent).toContain('As linhas da contagem são estornadas.')
    await type('input[name="password"]', 'senha-ficticia')
    Object.assign(props, { passwordError: 'Senha incorreta.', error: 'Esta contagem já foi estornada.' })
    await flushPromises()
    expect(dialog().querySelector<HTMLInputElement>('input[name="password"]')!.value).toBe('')
    expect(dialog().textContent).toContain('Senha incorreta.')
    expect(part('reversal-error')!.textContent).toContain('Esta contagem já foi estornada.')
  })

  it('turns into the refusal of frame F09, with a link for each code it can search', async () => {
    // Stock-Count 20 · case 6
    await open({ refusal: { code: 'COUNT_SUPERSEDED', lines: ['Água Mineral 500ml (CT-0032)', 'Cerveja Lata'] } })
    expect(dialog().textContent).toContain('Não é possível estornar')
    expect(dialog().textContent).toContain('Nada foi desfeito.')
    expect(part('refusal-title')!.textContent).toBe('Há uma contagem posterior destes insumos')
    const lines = [...dialog().querySelectorAll<HTMLElement>('[data-part="refusal-line"]')]
    expect(lines.map((line) => line.querySelector('a')?.textContent?.trim() ?? null)).toEqual(['Ver CT-0032', null])
    expect(lines[0]!.querySelector('a')!.getAttribute('href')).toContain('busca=CT-0032')
    expect(button('Estornar contagem')).toBeUndefined()
    expect(button('Entendi')).toBeDefined()
    wrapper!.unmount()
    document.body.innerHTML = ''

    await open({ refusal: { code: 'COUNT_REVERSAL_LABELS', lines: ['Molho de Tomate: L-0231-03'] } })
    expect(part('refusal-title')!.textContent).toBe('Etiqueta devolvida pela contagem já saiu de novo')
    const link = dialog().querySelector<HTMLAnchorElement>('[data-part="refusal-line"] a')!
    expect(link.textContent?.trim()).toBe('Ver lote')
    expect(link.getAttribute('href')).toContain('busca=L-0231')
  })
})
