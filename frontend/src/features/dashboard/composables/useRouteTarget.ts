import { type RouteLocationNamedRaw, useRouter } from 'vue-router'

type Target = (name: string, location?: Omit<RouteLocationNamedRaw, 'name'>) => RouteLocationNamedRaw | null

/** Where a text leads to, or null when that route does not exist: then it is only text. */
export function useRouteTarget(): Target {
  const router = useRouter()
  return (name, location = {}) => (router?.hasRoute(name) ? { ...location, name } : null)
}
