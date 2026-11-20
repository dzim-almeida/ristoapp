import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { Search, Sparkles } from '@lucide/vue'

import BaseButton from '../BaseButton/BaseButton.vue'
import BaseInput from '../BaseInput/BaseInput.vue'
import BaseSelect from '../BaseSelect/BaseSelect.vue'
import BaseFilterBar from './BaseFilterBar.vue'

const meta = {
  title: 'Base/BaseFilterBar',
  parameters: { layout: 'padded' },
} satisfies Meta

export default meta
type Story = StoryObj

const OPTIONS = [{ value: null, label: 'Todos os tipos' }]

/** A bar of a given width: one line when it fits, the search alone on top when it does not. */
function bar(width: string, count = 4): Story {
  return {
    render: () => ({
      components: { BaseButton, BaseFilterBar, BaseInput, BaseSelect },
      setup: () => ({ OPTIONS, Search, Sparkles, count: Array.from({ length: count }) }),
      template: `
        <div class="${width}">
          <BaseFilterBar>
            <template #search>
              <BaseInput type="search" :leading-icon="Search" placeholder="Pesquisar por item, código ou usuário..." aria-label="Pesquisar" />
            </template>
            <BaseSelect v-for="(_, index) in count" :key="index" :model-value="null" :options="OPTIONS" :label="'Filtro ' + (index + 1)" class="md:w-44" />
            <template #end><BaseButton :leading-icon="Sparkles">Aceitar todas as sugestões (3)</BaseButton></template>
          </BaseFilterBar>
        </div>`,
    }),
  }
}

export const Wide = bar('w-[1400px]', 3)
export const Narrow = bar('w-[1000px]', 5)
export const Phone = bar('w-[360px]', 3)
