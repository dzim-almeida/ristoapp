// Label, icon and tone of each role and status, shared by badges, filters, menu and
// dialogs (Team 04 §9.5). Here and not in constants.ts: it imports icons (rule §2).
import { Boxes, ChefHat, Shield, type LucideIcon } from '@lucide/vue'

import type { BadgeTone, IconTileTone, SelectOption } from '@/shared/components'

import { ROLE_LABELS, STATUS_LABELS } from '../constants'
import type { MemberRole, MemberStatus } from '../types'

interface RolePresentation {
  label: string
  icon: LucideIcon
  tone: BadgeTone & IconTileTone
  /** What the role will do, as approved in the Figma (Team 05 §7.2). */
  description: string
}

export const ROLE_PRESENTATION: Record<MemberRole, RolePresentation> = {
  admin: {
    label: ROLE_LABELS.admin,
    icon: Shield,
    tone: 'brand',
    description: 'Acesso irrestrito a relatórios fiscais, estoque, compras e gestão de equipe.',
  },
  stockist: {
    label: ROLE_LABELS.stockist,
    icon: Boxes,
    tone: 'violet',
    description: 'Acesso a entradas, saídas, contagem cíclica e valoração de inventário.',
  },
  cook: {
    label: ROLE_LABELS.cook,
    icon: ChefHat,
    tone: 'amber',
    description: 'Acesso a fichas técnicas, fracionamento e baixa de insumos em tempo real.',
  },
}

// The pending tone is info, a state the Figma does not show (Team 04 D3)
export const STATUS_PRESENTATION: Record<MemberStatus, { label: string; tone: BadgeTone }> = {
  active: { label: STATUS_LABELS.active, tone: 'success' },
  pending: { label: STATUS_LABELS.pending, tone: 'info' },
  inactive: { label: STATUS_LABELS.inactive, tone: 'neutral' },
}

export const ROLES: MemberRole[] = ['admin', 'stockist', 'cook']

/** Roles the viewer may give: only the owner gives "admin" (ADR-002). The filters keep ROLES. */
export function assignableRoles(isOwner: boolean): MemberRole[] {
  return isOwner ? ROLES : ROLES.filter((role) => role !== 'admin')
}

export const ROLE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os Cargos' },
  ...ROLES.map((role) => ({ value: role, label: ROLE_LABELS[role] })),
]

export const STATUS_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os Status' },
  ...(['active', 'pending', 'inactive'] as const).map((status) => ({ value: status, label: STATUS_LABELS[status] })),
]
