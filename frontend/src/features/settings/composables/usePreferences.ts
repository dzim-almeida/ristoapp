import { useQuery } from '@tanstack/vue-query'

import { settingsKeys } from '../constants'
import { settingsService } from '../service'

/** The saved preferences of the user (Settings 01); Aparência only reads them in the MVP (decision 25). */
export function usePreferences() {
  return useQuery({ queryKey: settingsKeys.preferences(), queryFn: () => settingsService.getPreferences() })
}
