import { useQuery } from '@tanstack/vue-query'

import { operationalKeys } from '../constants'
import { operationalService } from '../service'

/** Devices of the company and the blocks of the last 7 days (Operational 06). */
export function useDevices() {
  const devices = useQuery({ queryKey: operationalKeys.devices(), queryFn: operationalService.listDevices })
  const alerts = useQuery({ queryKey: operationalKeys.alerts(), queryFn: operationalService.listAlerts })
  return { devices, alerts }
}
