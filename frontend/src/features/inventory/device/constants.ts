// Constants of the "Insumos" and the loss of the shared device (Operational 13). Features do not import
// each other, so the lots route of the device is written here as text, as the other features do.

/** The lots page of the device: "Ver lotes" of a semi-prepared item goes there (Operational 13 §10.1). */
export const DEVICE_LOTS_ROUTE_NAME = 'dispositivo-producao-lotes'

/** Items per page of the device list. */
export const ITEM_PAGE_SIZE = 20

/** The five causes of a loss, as the cook sees them (Inventory 39). */
export const LOSS_CAUSE_LABELS = {
  spoiled: 'Estragou',
  dropped: 'Queda ou quebra',
  contamination: 'Contaminação',
  prep_error: 'Erro de preparo',
  other: 'Outro',
} as const

/** Text of the PIN of a cook who has not created one yet (Operational 13 §11, proposed). */
export const PIN_NOT_SET_MESSAGE = 'Você ainda não criou seu PIN. Crie em Minha conta, no app.'

/** The cause of a loss, as the API takes it (Inventory 39). */
export type LossCause = keyof typeof LOSS_CAUSE_LABELS
