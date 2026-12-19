// The form of a purchase list (Purchasing 16 §7.1): data, calendar and items
import { z } from 'zod'

import { localToday } from '../utils'

import {
  PURCHASE_LIST_DESCRIPTION_MAX,
  PURCHASE_LIST_ITEMS_MAX,
  PURCHASE_LIST_NAME_MAX,
  PURCHASE_LIST_NAME_MIN,
  purchaseListFrequencySchema,
  purchaseListItemSchema,
  purchaseListStatusSchema,
} from './purchase-list.schema'

const NAME_MESSAGE = 'Informe o nome da lista, com 2 a 120 caracteres.'

/** The item as the table shows it (a new one is built from the search by `listItemFromOption`). */
export const listFormItemSchema = purchaseListItemSchema

export const purchaseListFormSchema = z
  .object({
    name: z.string().trim().min(PURCHASE_LIST_NAME_MIN, NAME_MESSAGE).max(PURCHASE_LIST_NAME_MAX, NAME_MESSAGE),
    description: z.string().max(PURCHASE_LIST_DESCRIPTION_MAX, 'Use no máximo 500 caracteres.'),
    status: purchaseListStatusSchema,
    frequency: purchaseListFrequencySchema,
    weekdays: z.array(z.number().int().min(1).max(7)),
    monthDay: z.number().int().min(1).max(31).nullable(),
    startsOn: z.string().nullable(), // 'YYYY-MM-DD'; null while the typed text is not a real day
    startsOnChanged: z.boolean(), // only a changed date is checked against today (Purchasing 10 §6.5)
    items: z.array(listFormItemSchema).max(PURCHASE_LIST_ITEMS_MAX, 'Limite de 100 insumos por lista.'),
  })
  .superRefine((values, ctx) => {
    if (values.frequency === 'weekly' && values.weekdays.length === 0) {
      ctx.addIssue({ code: 'custom', path: ['weekdays'], message: 'Escolha ao menos um dia da semana.' })
    }
    if (values.frequency === 'monthly' && values.monthDay === null) {
      ctx.addIssue({ code: 'custom', path: ['monthDay'], message: 'Escolha o dia do mês.' })
    }
    if (values.startsOn === null) {
      ctx.addIssue({ code: 'custom', path: ['startsOn'], message: 'Informe a data no formato dd/mm/aaaa.' })
    } else if (values.startsOnChanged && values.startsOn < localToday(new Date())) {
      ctx.addIssue({ code: 'custom', path: ['startsOn'], message: 'A data de início não pode ser anterior a hoje.' })
    }
    if (values.items.length === 0) {
      ctx.addIssue({ code: 'custom', path: ['items'], message: 'Inclua ao menos um insumo.' })
    }
  })
