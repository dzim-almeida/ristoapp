# Pydantic: `StringConstraints` numa união com `None` quebra com `null` explícito

- **Data:** 2026-10-08
- **Módulo:** _shared
- **Spec relacionada:** Inventory 02 (bug), Inventory 04 (correção)
- **Tipo:** armadilha

## Contexto
`sku: Annotated[str | None, BeforeValidator(...), StringConstraints(max_length=40)]` passava nos testes com o campo ausente, mas `{"sku": null}` respondia `500` ("Unable to apply constraint 'max_length' to supplied value None").

## Aprendizado
Em `Annotated[str | None, StringConstraints(...)]` a restrição vale para a união inteira, inclusive o `None`. O `TypeError` não vira erro de validação: sobe como `500`.

## Como aplicar
Restrição só no ramo do texto: `Annotated[Annotated[str, StringConstraints(...)] | None, BeforeValidator(...)]`. Em campo opcional de texto, teste também o `null` explícito, não só o campo ausente.
