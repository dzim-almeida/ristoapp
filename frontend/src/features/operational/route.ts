// Routes of the operational module (NAV-02, Operational 06 to 08)
import { KeyRound } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { DEVICES_ROUTE_NAME, MY_PIN_ROUTE_NAME } from './constants'

/** Pages of Configurações (admin only, from the parent route): the devices (Operational 06). */
export const operationalSettingsRoutes: RouteRecordRaw[] = [
  {
    path: 'dispositivos',
    name: DEVICES_ROUTE_NAME,
    component: () => import('./views/DevicesView.vue'),
    meta: { title: 'Dispositivos operacionais' },
  },
]

/** "Minha conta › Meu PIN", only for cooks, in the user menu (Operational 07). */
export const operationalAccountRoutes: RouteRecordRaw[] = [
  {
    path: 'minha-conta',
    meta: { title: 'Minha conta' },
    redirect: { name: MY_PIN_ROUTE_NAME },
    children: [
      {
        path: 'meu-pin',
        name: MY_PIN_ROUTE_NAME,
        component: () => import('./views/MyPinView.vue'),
        meta: { title: 'Meu PIN', roles: ['cook'], accountMenu: { icon: KeyRound, order: 10 } },
      },
    ],
  },
]

/** Full-screen routes of the device (pairing, deactivated), outside the DeviceLayout (Operational 08). */
export const operationalDeviceRoutes: RouteRecordRaw[] = []
