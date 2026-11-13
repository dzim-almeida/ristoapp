import type { Meta, StoryObj } from '@storybook/vue3-vite'
import { BookOpen, ChefHat, Package } from '@lucide/vue'
import { defineComponent, h } from 'vue'
import { RouterView, useRoute, useRouter, type RouteRecordRaw } from 'vue-router'

import { clearDeviceState, setDeviceState } from '@/shared/api/device'

import { DEVICE_HOME_ROUTE_NAME } from '../MainLayout/navigation'
import DeviceLayout from './DeviceLayout.vue'

const FakePage = defineComponent(() => {
  const route = useRoute()
  return () => h('h1', { class: 'font-heading text-2xl font-semibold text-text' }, route.meta.title)
})

const device = { device: true, public: true }

// Fictitious children until Production 19 and Tech-spec 16 give the real ones
const DEVICE_ROUTES: RouteRecordRaw[] = [
  {
    path: '/story-dispositivo',
    name: DEVICE_HOME_ROUTE_NAME,
    component: RouterView,
    meta: device,
    children: [
      { path: 'producoes', name: 'story-producoes', component: FakePage, meta: { ...device, title: 'Produções', nav: { icon: ChefHat, order: 10 } } },
      { path: 'lotes', name: 'story-lotes', component: FakePage, meta: { ...device, title: 'Lotes e Validade', nav: { icon: Package, order: 20 } } },
      { path: 'fichas', name: 'story-fichas', component: FakePage, meta: { ...device, title: 'Fichas Técnicas', nav: { icon: BookOpen, order: 30 } } },
    ],
  },
]

const VIEWPORTS = {
  desktop: { name: 'Desktop 1440 × 900', styles: { width: '1440px', height: '900px' }, type: 'desktop' },
  tabletLandscape: { name: 'Tablet 1280 × 800', styles: { width: '1280px', height: '800px' }, type: 'tablet' },
  tablet: { name: 'Tablet 768 × 1024', styles: { width: '768px', height: '1024px' }, type: 'tablet' },
  phone: { name: 'Celular 390 × 844', styles: { width: '390px', height: '844px' }, type: 'mobile' },
}

interface DeviceArgs {
  name: string | null
}

const meta = {
  title: 'Layout/DeviceLayout',
  parameters: {
    layout: 'fullscreen',
    viewport: { options: VIEWPORTS },
    a11y: { context: 'body', config: { rules: [{ id: 'region', enabled: false }] } },
  },
  globals: { viewport: { value: 'desktop', isRotated: false } },
  args: { name: 'Bancada quente' },
  render: (args) => ({
    setup() {
      const router = useRouter()
      for (const route of DEVICE_ROUTES) {
        if (!router.getRoutes().some((r) => r.path === route.path)) router.addRoute(route)
      }
      if (args.name) setDeviceState({ id: 'story', name: args.name, status: 'active' })
      else clearDeviceState()
      void router.replace('/story-dispositivo/producoes')
      return () => h(DeviceLayout)
    },
  }),
} satisfies Meta<DeviceArgs>

export default meta
type Story = StoryObj<typeof meta>

export const Paired: Story = {}
export const Loading: Story = { args: { name: null } }
export const Phone: Story = { globals: { viewport: { value: 'phone', isRotated: false } } }
