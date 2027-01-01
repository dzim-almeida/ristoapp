// "Grupos e insumos" has up to seven columns: with the gutters of BaseTable the last one would leave the card, and
// nothing would say it is there. In full, for Tailwind to find the classes.
export const GUTTERS = {
  first: 'pl-4! pr-1.5! @4xl:pr-2.5! @6xl:px-6!',
  inner: 'px-1.5! @4xl:px-2.5! @6xl:px-6!',
  last: 'pr-4! pl-1.5! @4xl:pl-2.5! @6xl:px-6!',
} as const
/** The box of the name in the first column. */
export const NAME_BOX = 'max-w-40 min-w-36 @4xl:max-w-52 @6xl:max-w-64'
