// Adapter between the session and the layout (UI-03 §10.9, revision 3). No layout
// part reads the session: shared/ must not import from features/, so main.ts
// provides CURRENT_USER from the auth store.
import { computed, inject, type ComputedRef, type InjectionKey } from 'vue'

export interface CurrentUser {
  name: string
  email: string
  /** Role shown ("Chef Executivo"). null while the roles module does not exist. */
  role: string | null
  /**
   * Technical role of the session (admin, stockist, cook): decides which sidebar items
   * appear (Team 04 §5.3). Not the role shown above.
   */
  accessRole: string | null
}

export const CURRENT_USER: InjectionKey<ComputedRef<CurrentUser | null>> = Symbol('CurrentUser')

/** Maps the session user. The only place to change when the roles module exists. */
export function toCurrentUser(
  user: { name?: string | null; email: string },
  accessRole: string | null = null,
): CurrentUser {
  // TODO(cargos): mapear o cargo quando o módulo for concluído
  return { name: user.name ?? '', email: user.email, role: null, accessRole }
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
    /** Secondary line of the card and the menu: the role, or the e-mail while there is none. */
    secondary: computed(() => user?.value?.role ?? user?.value?.email ?? ''),
  }
}
