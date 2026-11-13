// Routes of the operational module (NAV-02, Operational 06 to 08)
import type { RouteRecordRaw } from 'vue-router'

import { DEVICES_ROUTE_NAME } from './constants'

/** Pages of Configurações (admin only, from the parent route): the devices (Operational 06). */
export const operationalSettingsRoutes: RouteRecordRaw[] = [
  {
    path: 'dispositivos',
    name: DEVICES_ROUTE_NAME,
    component: () => import('./views/DevicesView.vue'),
    meta: { title: 'Dispositivos operacionais' },
  },
]

/** Full-screen routes of the device (pairing, deactivated), outside the DeviceLayout (Operational 08). */
export const operationalDeviceRoutes: RouteRecordRaw[] = []
