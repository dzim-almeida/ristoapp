const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "fornecedor" or "fornecedores" in the range of the table footer. */
export function suppliersNoun(count: number): string {
  return count === 1 ? 'fornecedor' : 'fornecedores'
}

/** "Sem vendedores", "1 vendedor" or "N vendedores". */
export function vendorCountText(count: number): string {
  if (count === 0) return 'Sem vendedores'
  return count === 1 ? '1 vendedor' : `${count} vendedores`
}

/** "15/12/2026", in the browser time zone. Copied from the inventory: a feature does not import another. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}
