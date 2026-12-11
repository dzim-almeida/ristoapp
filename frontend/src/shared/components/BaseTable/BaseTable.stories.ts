import { Boxes, Shield } from '@lucide/vue'
import type { Meta, StoryObj } from '@storybook/vue3-vite'

import BaseAvatar from '../BaseAvatar/BaseAvatar.vue'
import BaseBadge from '../BaseBadge/BaseBadge.vue'
import BaseEmptyState from '../BaseEmptyState/BaseEmptyState.vue'
import BaseTable from './BaseTable.vue'
import type { TableColumn } from './types'

const PHONE = { name: 'Celular 375 × 812', styles: { width: '375px', height: '812px' }, type: 'mobile' }

interface Sample {
  id: string
  name: string
  detail: string
  kind: 'a' | 'b'
  status: 'on' | 'off'
  date: string
}

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Pessoa' },
  { key: 'kind', label: 'Tipo' },
  { key: 'status', label: 'Status' },
  { key: 'date', label: 'Data' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const ROWS: Sample[] = [
  { id: '1', name: 'Pessoa Exemplo Um', detail: 'um@exemplo.com', kind: 'a', status: 'on', date: '15/06/2024' },
  { id: '2', name: 'Pessoa Exemplo Dois', detail: 'dois@exemplo.com', kind: 'b', status: 'on', date: '03/07/2024' },
  { id: '3', name: 'Pessoa Exemplo Três', detail: 'tres@exemplo.com', kind: 'b', status: 'off', date: '14/02/2024' },
]

// No component in the meta: a generic component (<Row>) has no props type for the controls
const meta = {
  title: 'Base/BaseTable',
  parameters: { layout: 'padded', viewport: { options: { phone: PHONE } } },
} satisfies Meta

export default meta
type Story = StoryObj

function table(props: string, rows: Sample[] = ROWS): Story {
  return {
    render: () => ({
      components: { BaseTable, BaseAvatar, BaseBadge, BaseEmptyState },
      setup: () => ({
        COLUMNS,
        rows,
        Shield,
        Boxes,
        rowKey: (row: Sample) => row.id,
        muted: (row: Sample) => row.status === 'off',
        // A group opens where the kind changes (Sales 12, the pairing groups)
        byKind: (row: Sample, index: number) => (index === 0 || rows[index - 1]!.kind !== row.kind ? row.kind : null),
        // The first row opens its band (UI 16, the pairing picker)
        firstExpanded: (row: Sample) => row.id === rows[0]?.id,
      }),
      template: `
        <div class="max-w-[960px]">
          <BaseTable :columns="COLUMNS" :rows="rows" :row-key="rowKey" caption="Tabela de exemplo" ${props}>
            <template #cell-name="{ row }">
              <div class="flex items-center gap-3">
                <BaseAvatar :name="row.name" size="sm" />
                <div class="min-w-0">
                  <p class="truncate font-semibold">{{ row.name }}</p>
                  <p class="truncate text-xs text-text-muted">{{ row.detail }}</p>
                </div>
              </div>
            </template>
            <template #cell-kind="{ row }">
              <BaseBadge :tone="row.status === 'off' ? 'neutral' : row.kind === 'a' ? 'brand' : 'violet'" :icon="row.kind === 'a' ? Shield : Boxes" size="md">
                {{ row.kind === 'a' ? 'Tipo A' : 'Tipo B' }}
              </BaseBadge>
            </template>
            <template #cell-status="{ row }">
              <BaseBadge :tone="row.status === 'on' ? 'success' : 'neutral'" shape="pill" uppercase dot>
                {{ row.status === 'on' ? 'Ativo' : 'Inativo' }}
              </BaseBadge>
            </template>
            <template #cell-actions>…</template>
            <template #group="{ group }">
              <p class="bg-surface-muted px-4 py-2.5 text-2xs font-semibold tracking-wider text-text-muted uppercase">Tipo {{ group.toUpperCase() }}</p>
            </template>
            <template #expanded="{ row }">
              <p class="text-sm text-text-body">Faixa aberta abaixo de {{ row.name }}: um campo, um aviso ou um formulário curto.</p>
            </template>
            <template #card="{ row }">
              <div class="flex items-center justify-between gap-3">
                <div class="min-w-0">
                  <p class="truncate font-semibold">{{ row.name }}</p>
                  <p class="truncate text-xs text-text-muted">{{ row.detail }}</p>
                </div>
                <BaseBadge :tone="row.status === 'on' ? 'success' : 'neutral'" shape="pill" uppercase dot>
                  {{ row.status === 'on' ? 'Ativo' : 'Inativo' }}
                </BaseBadge>
              </div>
            </template>
            <template #empty>
              <BaseEmptyState title="Nada encontrado" description="Ajuste a busca ou os filtros." as="h3" />
            </template>
          </BaseTable>
        </div>`,
    }),
  }
}

export const WithData = table(':row-muted="muted"')
export const Loading = table(':loading="true"', [])
export const Empty = table('', [])
export const Phone: Story = { ...table(':row-muted="muted"'), globals: { viewport: { value: 'phone', isRotated: false } } }
/** Rows in groups, each opened by a full-width row (Sales 12). */
export const Grouped = table(':group-of="byKind"')
/** A full-width band under the first row (UI 16). */
export const ComLinhaExpandida = table(':row-expanded="firstExpanded"')
/** `stacked`: each row as a card, the screen decides when (Stock-Count 13). */
export const Cartoes: Story = { ...table('stacked :row-muted="muted"'), globals: { viewport: { value: 'phone', isRotated: false } } }
