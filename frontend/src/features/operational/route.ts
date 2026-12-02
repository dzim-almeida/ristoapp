// Routes of the operational module (NAV-02, Operational 06 to 08)
import { KeyRound } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { DEVICES_ROUTE_NAME, MY_PIN_ROUTE_NAME } from './constants'
import { DEVICE_PAIR_ROUTE_NAME, DEVICE_REVOKED_ROUTE_NAME } from './device/guard'

/**
 * Pages of Configurações (NAV-03 §3): the devices in Restaurante, admin only (Operational 06),
 * and Meu PIN in Minha Conta, only for cooks and in the user menu (Operational 07).
 */
export const operationalSettingsRoutes: RouteRecordRaw[] = [
  {
    path: 'dispositivos',
    name: DEVICES_ROUTE_NAME,
    component: () => import('./views/DevicesView.vue'),
    meta: {
      title: 'Dispositivos operacionais',
      description: 'Aparelhos compartilhados da cozinha. Os cozinheiros confirmam as ações com o próprio PIN.',
      roles: ['admin'],
      settingsGroup: 'restaurant',
      settingsOrder: 40,
    },
  },
  {
    path: 'meu-pin',
    name: MY_PIN_ROUTE_NAME,
    component: () => import('./views/MyPinView.vue'),
    meta: {
      title: 'Meu PIN',
      description:
        'Use o PIN para confirmar as ações no aparelho da cozinha. Para cadastrar ou trocar, confirme a senha da sua conta.',
      roles: ['cook'],
      accountMenu: { icon: KeyRound, order: 40 },
      settingsGroup: 'account',
      settingsOrder: 50,
    },
  },
]

/** Full-screen routes of the device (pairing, deactivated), outside the DeviceLayout (Operational 08). */
export const operationalDeviceRoutes: RouteRecordRaw[] = [
  {
    path: '/dispositivo/parear',
    name: DEVICE_PAIR_ROUTE_NAME,
    component: () => import('./device/views/DevicePairView.vue'),
    meta: { device: true, public: true, title: 'Parear aparelho' },
  },
  {
    path: '/dispositivo/desativado',
    name: DEVICE_REVOKED_ROUTE_NAME,
    component: () => import('./device/views/DeviceRevokedView.vue'),
    meta: { device: true, public: true, title: 'Dispositivo desativado' },
  },
]

export { installDeviceGuard } from './device/guard'
