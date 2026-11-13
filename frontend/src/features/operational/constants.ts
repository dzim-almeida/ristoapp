export const operationalKeys = {
  all: ['operational'] as const,
  devices: () => [...operationalKeys.all, 'devices'] as const,
  alerts: () => [...operationalKeys.all, 'alerts'] as const,
}

export const DEVICES_ROUTE_NAME = 'dispositivos'

export const DEVICE_STATUS_LABELS = {
  pending: 'Aguardando pareamento',
  active: 'Ativo',
  revoked: 'Revogado',
} as const
