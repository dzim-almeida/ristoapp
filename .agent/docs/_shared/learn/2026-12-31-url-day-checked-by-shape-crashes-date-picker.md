# Data vinda da URL: conferir só o formato deixa o seletor de datas estourar

- **Data:** 2026-12-31
- **Módulo:** _shared
- **Spec relacionada:** Sales 37 e 41
- **Tipo:** armadilha

## Contexto
A tela de lançar vendas e o histórico preenchem o período por `?de=&ate=`, conferidos com `\d{4}-\d{2}-\d{2}`.

## Aprendizado
`parseDate` do `@internationalized/date` (usado pelo `BaseDateRangePicker`) lança `RangeError` num dia que não existe (`2026-02-30`), e a tela quebra ao montar. O formato certo não garante o dia. Os testes passavam porque só usavam datas válidas ou fora do formato.

## Como aplicar
Data de fora da aplicação (URL, armazenamento) passa por uma checagem de calendário antes de chegar ao seletor: ida e volta pelo número do dia (`isCalendarDay` em `features/sales/utils.ts`). Teste com `2026-02-30`.
