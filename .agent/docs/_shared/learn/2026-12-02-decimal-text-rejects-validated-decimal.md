# Request com número como texto recusa o `Decimal` já validado: recrie com `model_construct`

- **Data:** 2026-12-02
- **Módulo:** _shared
- **Spec relacionada:** Operational 09
- **Tipo:** armadilha

## Contexto
O lote de etiquetas do aparelho valida as operações no próprio schema e depois monta os requests do `inventory` (`LabelUseRequest`, `LabelReturnRequest`, `LabelLeftoverRequest`) para chamar as gravações do app.

## Aprendizado
As quantidades usam `MovementQuantity`, com o validador `DecimalText`, que exige o número **como texto** no JSON. Montar o request com o `Decimal` que o primeiro schema já produziu dispara `ValidationError` ("Envie o número como texto"), que não é `AppError` e vira `500`.

## Como aplicar
Quando um módulo monta o request de outro a partir de valores já validados pelo mesmo tipo, use `Request.model_construct(...)`. Se os valores ainda não foram validados, passe o texto (`str(quantity)`) e deixe o schema validar.
