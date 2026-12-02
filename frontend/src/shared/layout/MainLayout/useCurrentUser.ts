// Adapter between the session and the layout (UI-03 §10.9, revision 3). No layout
// part reads the session: shared/ must not import from features/, so main.ts
// provides CURRENT_USER from the auth store.
import { computed, inject, type ComputedRef, type InjectionKey } from 'vue'

export interface CurrentUser {
  name: string
  email: string
  /** Role shown ("Administrador"), from the technical role; null without one. */
  role: string | null
  /**
   * Technical role of the session (admin, stockist, cook): decides which sidebar items
   * appear (Team 04 §5.3). Not the role shown above.
   */
  accessRole: string | null
  /** Name of the restaurant shown under the user (decision 8 of the settings agreement). */
  companyName: string | null
}

export const CURRENT_USER: InjectionKey<ComputedRef<CurrentUser | null>> = Symbol('CurrentUser')

/** Label of each technical role; shared/ cannot read the one of the auth feature (NAV-03 revision 1). */
const ROLE_LABELS: Record<string, string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }

/** Maps the session user and the name of its restaurant (NAV-03 revision 1). */
export function toCurrentUser(
  user: { name?: string | null; email: string },
  accessRole: string | null = null,
  companyName: string | null = null,
): CurrentUser {
  const role = accessRole ? (ROLE_LABELS[accessRole] ?? null) : null
  return { name: user.name ?? '', email: user.email, role, accessRole, companyName }
}

export function useCurrentUser() {
  const user = inject(CURRENT_USER, null)

  return {
    user: computed(() => user?.value ?? null),
    /** Name for the avatar initials: empty without a real name (the avatar shows the icon). */
    name: computed(() => user?.value?.name.trim() ?? ''),
    /** Name shown: the e-mail when the session has no name. */
    displayName: computed(() => user?.value?.name.trim() || user?.value?.email || ''),
    /** Technical role of the session, or null without a session. */
    accessRole: computed(() => user?.value?.accessRole ?? null),
    /** Role shown, or null. */
    role: computed(() => user?.value?.role ?? null),
    /** Name of the restaurant, or null. */
    companyName: computed(() => user?.value?.companyName ?? null),
    /** E-mail of the user. */
    email: computed(() => user?.value?.email ?? ''),
  }
}
