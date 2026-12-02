import { useQuery } from '@tanstack/vue-query'

import { accountKeys } from '../constants'
import { authService } from '../service'

/** The own profile, company and terms (Auth 20): Meu Perfil and Termos e Privacidade read it. */
export function useMyAccount() {
  return useQuery({ queryKey: accountKeys.me(), queryFn: () => authService.getMe() })
}
