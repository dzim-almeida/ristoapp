export const operationalKeys = {
  all: ['operational'] as const,
  devices: () => [...operationalKeys.all, 'devices'] as const,
  alerts: () => [...operationalKeys.all, 'alerts'] as const,
}

export const DEVICES_ROUTE_NAME = 'dispositivos'
export const MY_PIN_ROUTE_NAME = 'meu-pin'

export const DEVICE_STATUS_LABELS = {
  pending: 'Aguardando pareamento',
  active: 'Ativo',
  revoked: 'Revogado',
} as const
