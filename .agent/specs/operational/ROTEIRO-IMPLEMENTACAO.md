# Roteiro de implementação — `operational`

Série do Modo Operacional (acordo revisado em 2026-11-13): 21 specs em 8 módulos. Cada mudança de módulo fica numa spec desse módulo (skill `spec` §2.4), e este roteiro dá a ordem única.

Uma branch para a série (`feat/operational-device`), um commit por spec concluída e um único PR para `develop` no fim (`AGENT.md` §7).

## Ordem

| Passo | Spec | Módulo | Camada | Depende de | Skills |
|-------|------|--------|--------|------------|--------|
| 1 | [CORE-02](../core/completed/SPEC-02-TENANT-CONTEXT-CORE.md) | `core` | Backend | — | `doc`, `tdd` |
| 2 | [Auth 17](../auth/completed/SPEC-17-OPERATIONAL-CONTRACT-AUTH.md) | `auth` | Backend | — | `doc`, `tdd` |
| 3 | [Operational 01](./completed/SPEC-01-DEVICE-OPERATIONAL.md) | `operational` | Backend | 1, 2 | `doc`, `tdd`, `migration` |
| 4 | [Operational 02](./completed/SPEC-02-PIN-OPERATIONAL.md) | `operational` | Backend | 2, 3 | `doc`, `tdd`, `migration` |
| 5 | [Transactions 15](../transactions/completed/SPEC-15-DEVICE-ID-LEDGER-TRANSACTIONS.md) | `transactions` | Backend | — | `doc`, `tdd` |
| 6 | [Inventory 22](../inventory/completed/SPEC-22-DEVICE-CONTRACT-INVENTORY.md) | `inventory` | Backend | 1, 5 | `doc`, `tdd` |
| 7 | [Tech-spec 15](../tech-spec/completed/SPEC-15-TENANT-READS-TECH-SPEC.md) | `tech-spec` | Backend | 1 | `doc`, `tdd` |
| 8 | [Production 17](../production/completed/SPEC-17-DEVICE-CONTRACT-PRODUCTION.md) | `production` | Backend | 1, 5, 6 | `doc`, `tdd`, `migration` |
| 9 | [Operational 03](./completed/SPEC-03-DEVICE-READ-OPERATIONAL.md) | `operational` | Backend | 3, 4, 6, 7, 8 | `doc`, `tdd`, `migration` |
| 10 | [Operational 04](./completed/SPEC-04-DECLARED-WRITES-OPERATIONAL.md) | `operational` | Backend | 6, 8, 9 | `doc`, `tdd` |
| 11 | [Operational 05](./completed/SPEC-05-PROTECTED-ACTIONS-OPERATIONAL.md) | `operational` | Backend | 10 | `doc`, `tdd` |
| 12 | [UI 11](../components/completed/SPEC-11-PIN-INPUT-PAD-UI.md) | `components` | Frontend | — | `doc`, `tdd`, `design` |
| 13 | [UI 12](../components/completed/SPEC-12-OPERATOR-PICKER-UI.md) | `components` | Frontend | — | `doc`, `tdd`, `design` |
| 14 | [UI 13](../components/completed/SPEC-13-DEVICE-LAYOUT-UI.md) | `components` | Frontend | — | `doc`, `tdd`, `design` |
| 15 | [NAV-02](../nav/completed/SPEC-02-DEVICE-AREA-NAV.md) | `nav` | Frontend | 14 | `doc`, `tdd` |
| 16 | [Operational 06](./completed/SPEC-06-FRONT-DEVICE-ADMIN-OPERATIONAL.md) | `operational` | Frontend | 3, 4 | `doc`, `tdd`, `design`, `verify` |
| 17 | [Operational 07](./completed/SPEC-07-FRONT-MY-PIN-OPERATIONAL.md) | `operational` | Frontend | 4, 12 | `doc`, `tdd`, `design`, `verify` |
| 18 | [Operational 08](./completed/SPEC-08-FRONT-DEVICE-PAIRING-OPERATIONAL.md) | `operational` | Frontend | 3, 9, 15 | `doc`, `tdd`, `design`, `verify` |
| 19 | [Production 18](../production/completed/SPEC-18-FRONT-RESPONSIBLE-FORMS-PRODUCTION.md) | `production` | Frontend | 8 | `doc`, `tdd`, `design` |
| 20 | [Tech-spec 16](../tech-spec/completed/SPEC-16-FRONT-DEVICE-READ-TECH-SPEC.md) | `tech-spec` | Frontend | 9, 15, 18 | `doc`, `tdd`, `verify` |
| 21 | [Production 19](../production/completed/SPEC-19-FRONT-DEVICE-MODE-PRODUCTION.md) | `production` | Frontend | 9, 10, 11, 12, 13, 15, 18, 19 | `doc`, `tdd`, `design`, `verify` |

```mermaid
graph LR
  CORE02[CORE-02] --> OP01[Op 01]
  AUTH17[Auth 17] --> OP01 --> OP02[Op 02]
  AUTH17 --> OP02
  TX15[Tx 15] --> INV22[Inv 22]
  CORE02 --> INV22 --> PR17[Prod 17]
  CORE02 --> TS15[TS 15]
  TX15 --> PR17
  OP02 --> OP03[Op 03]
  INV22 --> OP03
  TS15 --> OP03
  PR17 --> OP03 --> OP04[Op 04] --> OP05[Op 05]
  UI13[UI 13] --> NAV02[NAV-02]
  OP02 --> OP06[Op 06]
  UI11[UI 11] --> OP07[Op 07]
  NAV02 --> OP08[Op 08]
  OP03 --> OP08
  PR17 --> PR18[Prod 18]
  OP08 --> TS16[TS 16]
  OP05 --> PR19[Prod 19]
  UI12[UI 12] --> PR19
  OP08 --> PR19
  PR18 --> PR19
```

Os passos 5, 7 e 12 a 14 não dependem do `operational` e podem adiantar. A ordem da tabela é a sugerida para uma pessoa só.

## Antes de começar

- Configurar `OPERATIONAL_PAIRING_SECRET` no Render e no `.env` local (CORE-02).
- Confirmar que o Uvicorn do Render recebe o IP real com `--proxy-headers`, condição para o limite por IP (CORE-02).
- A Production 16 está reservada pelo redesenho da devolução (`feat/production-return-redesign`); esta série começa na Production 17.

## Atenção nos testes

O contador de PIN e as tentativas de pareamento usam sessão própria com commit (acordo, decisão 14). O fixture `db_session` não enxerga essa sessão, então os testes de sobrevivência ao rollback rodam com dados gravados de verdade e limpam o que criaram (aprendizado `2026-10-29-session-rollback-in-service-wipes-test-data`). Os arquivos de teste têm o prefixo do módulo, para não repetir nomes (aprendizado `2026-10-07-pytest-unique-test-basenames`).

## Verificação final ponta a ponta

Feita com a skill `verify`, nos quatro tamanhos de referência:
1. O admin cadastra "Bancada quente", o tablet pareia com o código, e o aparelho lista os cozinheiros com PIN na ordem LIFO.
2. No aparelho, um cozinheiro abre a produção declarando "Marcos", sem PIN. "Bruno" conclui com PIN, e o "Responsável" passa a ser Bruno no aparelho e no app.
3. Cancelamento por perda, descarte de lote e perda de vencidos pedem PIN. Separação, devolução e reimpressão pedem só o nome.
4. Quatro PINs errados mostram as tentativas restantes, e o quinto bloqueia o cozinheiro por 5 minutos. Vinte erros bloqueiam as confirmações do aparelho, e o admin vê os dois alertas.
5. "Gerar novo código" derruba o aparelho atual, que volta ao pareamento. A revogação mostra "Dispositivo desativado" na próxima requisição, sem desfazer as ações anteriores.
6. O app web abre, conclui e cancela como antes, sem seletor e sem PIN.

**Pronto quando:** os critérios de aceite das 21 specs passam, a verificação final é feita e o PR está pronto para revisão.
