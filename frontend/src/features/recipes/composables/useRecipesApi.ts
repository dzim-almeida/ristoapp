import { computed, inject } from 'vue'
import { routeLocationKey } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { deviceRecipesService } from '../device/service'
import { DEVICE_RECIPE_ROUTE_NAME, DEVICE_RECIPES_ROUTE_NAME, RECIPE_ROUTE_NAME, RECIPES_OVERVIEW_ROUTE_NAME } from '../route'
import { recipesService } from '../service'

/**
 * The app or the shared device, from the route (Tech-spec 16): which service reads the recipes,
 * what the reader may see and do, and which routes the list and the detail link to. On the
 * device there is no user session: the reader is the cook profile (operational decision 8).
 */
export function useRecipesApi() {
  // inject, not useRoute(): a part mounted without a router (a field in a test) reads the app
  const route = inject(routeLocationKey, null)
  const device = route?.matched.some((record) => record.meta.device) ?? false
  // The session store only when a permission is asked: the device never reads it (decision 34)
  const hasRole = (...roles: Parameters<ReturnType<typeof useAuthStore>['hasRole']>) =>
    device ? false : useAuthStore().hasRole(...roles)

  return {
    device,
    reader: device ? deviceRecipesService : recipesService,
    /** Cache keys of the device apart from the app's: the two never share answers. */
    scope: device ? (['device'] as const) : ([] as const),
    canEdit: computed(() => hasRole('admin', 'stockist')),
    isAdmin: computed(() => hasRole('admin')),
    canViewCosts: computed(() => !device && !useAuthStore().hasRole('cook')),
    overviewRouteName: device ? DEVICE_RECIPES_ROUTE_NAME : RECIPES_OVERVIEW_ROUTE_NAME,
    detailRouteName: device ? DEVICE_RECIPE_ROUTE_NAME : RECIPE_ROUTE_NAME,
  }
}
