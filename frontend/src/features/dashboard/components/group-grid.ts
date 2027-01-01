// The columns of "Grupos e insumos": four from 768 px on; below it, each group is a block with its account under the
// name, and the last column is the arrow (Dashboard 11 §4 and §5).
const COLUMNS = 'relative grid items-center gap-x-3 px-5 grid-cols-[minmax(0,1fr)_auto_3.25rem_1rem] md:gap-x-4'

// The amounts of a large restaurant ask for a wider CMV on a computer; on a tablet the account needs that room
export const GROUP_GRID = `${COLUMNS} md:grid-cols-[11.875rem_minmax(0,1fr)_5.75rem_4.875rem] xl:grid-cols-[11.875rem_minmax(0,1fr)_6.5rem_4.875rem]`
/** The same columns, with the name of the item under the name of its group. */
export const ITEM_GRID = `${COLUMNS} md:pl-11 md:grid-cols-[10.375rem_minmax(0,1fr)_5.75rem_4.875rem] xl:grid-cols-[10.375rem_minmax(0,1fr)_6.5rem_4.875rem]`

const ACCOUNT = 'min-w-0 row-start-2 md:col-start-2 md:row-start-1'
export const CELLS = {
  /** Over the whole width of the block on a phone. */
  account: `${ACCOUNT} col-span-full md:col-span-1`,
  cmv: 'col-start-2 row-start-1 text-right text-sm leading-5 font-bold whitespace-nowrap text-text tabular-nums md:col-start-3',
  percent: 'col-start-3 row-start-1 text-right text-sm leading-5 tabular-nums md:col-start-4',
} as const
