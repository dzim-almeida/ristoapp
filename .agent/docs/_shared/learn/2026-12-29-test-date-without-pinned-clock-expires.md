# Teste com data fixa e sem relógio fixo quebra sozinho quando a data passa

- **Data:** 2026-12-29
- **Módulo:** _shared
- **Spec relacionada:** SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING (caso 23)
- **Tipo:** armadilha

## Contexto
O CI da `develop` ficou vermelho num PR sem frontend (#56): `useSavePurchaseList.test.ts` esperava a mensagem da API ("No passado.") e recebia a do schema ("A data de início não pode ser anterior a hoje."). O teste usava `setStartsOn('2026-12-28')` sem fixar o relógio. No dia 29, a data virou passado, e o schema recusou antes de chamar a API mockada.

## Aprendizado
Uma data literal comparada com "hoje" (schema, `localToday`, prazo, vencimento) só vale enquanto o calendário não alcança a data. A falha aparece no primeiro CI depois da meia-noite, em qualquer PR, e parece regressão do código. Os testes irmãos do mesmo módulo fixavam o relógio; esse arquivo não.

## Como aplicar
- Teste que compara uma data literal com o dia atual fixa o relógio: `vi.useFakeTimers({ toFake: ['Date'] })` + `vi.setSystemTime(...)` no `beforeEach` e `vi.useRealTimers()` no `afterEach`. Só `Date`, para o TanStack Query e o `flushPromises` seguirem com os timers reais.
- CI vermelho num teste com data, sem mudança no arquivo: compare a data do teste com o dia em que o CI rodou antes de culpar o commit.
