# Verificação final C1 a C11 — contagem e etiqueta (ADR-003)

> **Arquivado em 2026-12-10.** Verificação já concluída. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [SUMMARY.md](../SUMMARY.md).

_Feita em 2026-12-07 pela sessão filha da série (skill `verify`, item 7 da §8.5 do [PROGRESSO](PROGRESSO-CONTAGEM-E-ETIQUETA.md)). Cenários: tabela do capítulo 4 do [acordo](../ACORDO-CONTAGEM-E-ETIQUETA.md) (§3.2) e §6 do [planejamento](../COMO-FUNCIONA.md). Semana-base: tomate 20 kg a R$ 8,00, refrigerante 48 un a R$ 3,00, molho e base zerados._

- **Commit verificado:** `3c7e0b2` (`feat/count-and-label`, sem alteração de código, teste, migração ou spec).
- **Escopo:** só este relatório e o PROGRESSO. Nada de produção foi alterado.

> **Revisão 1 (2026-12-07):** o C8 foi refeito no computador do usuário, com Docker e o navegador, no commit `bd830f9`: dados reconstruídos chegam aos **R$ 69,00** do acordo, com R$ 12,00 de diferença de preço (contraprova R$ 57,00), na API e nas telas. O C8 passa a ✅. Relatório e CMV por período abrem com os contratos novos, então os "Bloqueios de tela" abaixo valem só para o commit `3c7e0b2`. Detalhes em [`VERIFICACAO-C8.md`](VERIFICACAO-C8.md).

## Resumo

| Resultado | Cenários |
|-----------|----------|
| ✅ provado por API, com o número ou a resposta | C1, C2, C3, C4, C5, C6, C7, C9, C10, C11 (10) |
| ✅ parcial (princípio) | C8 (1): o valor R$ 69,00 não se reconstrói com os dados do acordo; a prova do efeito (R$ 12,00 de diferença de preço no CMV) foi aceita pelo usuário em 2026-12-07 (ver "Bloqueios") |
| ❌ falhou | nenhum (0) |
| ⛔ bloqueado | nenhum (0) |

**Telas:** nenhum cenário foi provado pelo navegador. A tela de CMV e a do relatório da contagem ainda chamam rotas removidas ou esperam o formato antigo (ver "Bloqueios de tela"), e o frontend não foi subido. A coluna "Tela" da tabela diz o que isso muda em cada cenário. A prova de cada ✅ é a resposta da API real.

Dois ✅ são de **prevenção**, não do número do acordo: **C3** e **C6**. O acordo mostra o valor que daria se a contagem fosse aceita incompleta (R$ 133,60 e R$ 28,00); o sistema não deixa chegar lá. Está na observação de cada um.

## Ambiente e método

- Sessão na nuvem, sem Docker: Postgres 16 do sistema, banco `ristoapp_verify` (só local, criado para esta verificação, migrado até `d9eac3448fcc`, a cabeça atual). Backend real (`uvicorn src.main:app`) em `127.0.0.1:8000`. Nada foi tocado no Neon.
- Cada cenário roda numa **empresa fictícia própria** (cadastro pelo `POST /auth/register`, e-mails `@example.com`, senha de sessão gerada e **não registrada**), para um cenário não contaminar o outro. As contas ficam no banco local.
- Tudo pela API, na ordem do acordo: Entrada (`POST /inventory/movements`, com `received_at` quando o cenário pede), receitas e OP (`POST /recipes/recipes`, `/production/orders`, `/completion` com 10 porções de 0,5 kg ou lote inteiro), leitura de etiqueta (`POST /inventory/label-uses` e, dentro da OP, `/production/orders/{id}/label-uses`), contagem de fechamento (`POST /stock-count/executions` com `scope: all`, medição, leitura de etiquetas e pesagem do pote na contagem, `submit`, `pendings`, `validate`) e o CMV (`GET /stock-count/cmv`).
- Todo cenário com CMV tem um **fechamento de abertura** (tomate 20 kg, refrigerante 48 un, molho e base 0), validado antes da semana. O ciclo é o intervalo entre esse fechamento e o da semana.
- Scripts no scratchpad da sessão (fora do repositório, não versionados).

## Tabela C1 a C11

| # | Cenário | Como foi verificado | Esperado | Resultado | Tela |
|---|---------|---------------------|----------|-----------|------|
| C1 | Semana base | Semana completa pela API (S1 a S11), `GET /stock-count/cmv` | R$ 140,00; físico igual | ✅ **R$ 140,00**: abertura 304,00 + compras 80,00 − fechamento 244,00. Partes: bruto contado 172,00, semi produzido 76,80, semi que saiu 32,00 + 12,80 (consumo da OP da base, na parte "outros") = 44,80. Saldos depois da validação: tomate 21 kg, refrigerante 28 un, molho 1,5 kg (saldo do lote 1,500 = etiquetas), base 4 kg. Pendência obrigatória: nenhuma. Aviso `purchase_after_marker` (a compra S10, depois do corte) | ⛔ CMV |
| C2 | 0,5 kg de molho sem leitura, etiquetas conferidas | A semana de C1 sem ler a porção 5; a contagem lê as porções 8 a 10 | R$ 140,00; físico igual | ✅ **R$ 140,00**, as mesmas partes e os mesmos saldos de C1. A contagem gravou no molho `count_consumption` de −0,500 kg e −R$ 6,40 (a etiqueta que faltou); `labels_missing` = 1 no resumo; lote do molho 1,500 kg | ⛔ CMV |
| C3 | O mesmo, sem conferir as etiquetas | A semana de C2, contagem sem ler as etiquetas do molho e da base | R$ 133,60; físico difere | ✅ **prevenido**: o `submit` é recusado com `422 ITEMS_PENDING` ("Há itens sem medição", Molho e Base de lasanha pendentes). O valor 133,60 não se forma: o sistema não aceita a contagem sem a conferência (o admin só a fecha excluindo os itens, e aí vale o C6). Não prova o número 133,60 | ⛔ CMV |
| C4 | 3 kg de tomate desviados | C1 com o tomate medido em 13 kg | R$ 164,00; físico igual | ✅ **R$ 164,00**: bruto contado 196,00 (172,00 + 24,00), fechamento 220,00; tomate 18 kg depois da compra S10; não explicado sobe pelos 3 kg | ⛔ CMV e relatório |
| C5 | OP usou 1 kg a mais que a ficha | C1 com o tomate medido em 15 kg (o lote do molho segue a R$ 12,80/kg, pela ficha) | R$ 148,00; físico igual | ✅ **R$ 148,00**: bruto contado 180,00, semi produzido 76,80 (igual a C1), fechamento 236,00; tomate 20 kg | ⛔ CMV e relatório |
| C6 | Tomate não contado | C1 com o tomate excluído da contagem de fechamento | R$ 28,00 não fecha CMV (115); físico difere | ✅ **prevenido**: `validate` 200, `completeness: partial`, `missing_items: 1` (Tomate); `GET /stock-count/cmv` devolve **`cycles: []`** e o ciclo em `incomplete` com `missing_items: 1`; `total` sem valor. O R$ 28,00 não aparece. Tomate fica em 35 kg (sem baixa), o físico difere como previsto | ⛔ CMV |
| C7 | OP aberta, 5 kg já retirados | Tomate 30 kg no livro, OP do molho aberta e sem concluir, contagem com 25 kg; depois conclui a OP (5 kg, 10 porções), tomate 22 kg e as 10 etiquetas lidas | R$ 40,00 na semana, −R$ 40,00 na seguinte; aviso (113) | ✅ **R$ 40,00** na primeira janela (bruto contado 40,00) e **−R$ 40,00** na segunda (bruto 24,00 − semi produzido 64,00); soma dos dois ciclos R$ 0,00. Aviso `order_open_at_cut` com a OP-2026-001 na primeira; `consumption_below_estimate` na segunda | ⛔ CMV |
| C8 | Compra mais cara depois da OP | Ver "Bloqueios": montei o cenário com tomate 20 kg a R$ 8,00, OP concluída (molho R$ 64,00), Entrada de 15 kg depois da OP, 14 kg usados | R$ 69,00; R$ 12,00 de diferença de preço no CMV | ✅ parcial (princípio). O R$ 69,00 não se reconstrói. Com a minha montagem: **R$ 60,00** com a compra a R$ 10,00/kg e **R$ 48,00** na contra-prova com a compra a R$ 8,00/kg: a diferença de preço (**R$ 12,00**) cai inteira no CMV, como diz o acordo. Aceito pelo usuário em 2026-12-07 como prova de princípio; o R$ 69,00 não foi reconstruído (script da simulação fora do repositório). | ⛔ CMV |
| C9 | OP de 8 kg com 1 kg no livro e compra nunca lançada | Tomate 1 kg no livro, OP do molho aberta e concluída (pede 8 kg), contagem com tomate 1 kg e as 10 etiquetas | −R$ 64,00; não bloqueia; aviso (113) | ✅ **−R$ 64,00** (bruto contado 0, semi produzido 64,00). A OP abriu e concluiu sem saldo (`status: completed`). Aviso `consumption_below_estimate`: real 0,000, estimado 8,000. Pendência obrigatória: nenhuma | ⛔ CMV |
| C10 | Compra recebida antes da medição e lançada depois | Tomate 30 kg no livro, 21 kg na prateleira (16 + 5 recebidos), contagem enviada, depois a Entrada de 5 kg com `received_at` anterior ao corte | R$ 112,00; a data do recebimento decide (104) | ✅ **R$ 112,00** (bruto contado 112,00, 14 kg a R$ 8,00). Entradas do ciclo 120,00 (80,00 + 40,00), fechamento 312,00; tomate 21 kg. Sem aviso `purchase_after_marker` e sem pendência: a compra entrou na referência | ⛔ CMV |
| C11 | Duas contagens abertas do tomate | Duas contagens do tomate (livro 30 kg), as duas medindo 24 kg, as duas enviadas | O saldo iria a 18 kg em vez de 24; a segunda exige recontagem (109) | ✅ A primeira validada baixou 6 kg: **tomate 24,000**. A segunda traz a pendência obrigatória `recount` (motivo `other_count`) e o `validate` dela volta **`409 VALIDATION_PENDINGS`**; o tomate segue em **24,000** (não foi a 18) | Não executada |

## Bloqueios

| Cenário | Bloqueio | Motivo |
|---------|----------|--------|
| C8 | Valor esperado não reconstruível | O acordo (§3.2) e o planejamento (§6) dão só "compra mais cara depois da OP", R$ 69,00 e "R$ 12,00 de diferença de preço". Não dizem o preço da compra, a quantidade, nem quanto do tomate foi usado. Testei combinações plausíveis da semana-base e nenhuma deu R$ 69,00 com R$ 12,00 de diferença. Falta o roteiro do script de simulação (fora do repositório, acordo §3.2). **Não é falha do código:** o efeito que o caso descreve (a diferença de preço entra no CMV) foi provado com R$ 12,00 exatos (R$ 60,00 contra R$ 48,00). Para fechar o C8, o usuário precisa informar os dados do cenário. **Resolvido por aceite do usuário em 2026-12-07:** a prova de princípio (R$ 12,00 de diferença de preço no CMV: R$ 60,00 contra R$ 48,00) foi aceita como cumprimento do C8; o R$ 69,00 não será reconstruído, porque os dados do script da simulação não estão disponíveis. |

## Bloqueios de tela

Nenhum cenário foi percorrido no navegador. Os bloqueios são de código do frontend, não do backend, e foram conferidos contra a API ao vivo:

| Tela | O que chama | O que a API devolve hoje | Efeito |
|------|-------------|--------------------------|--------|
| Movimentações (`frontend/src/features/movements/service.ts`, linhas 108, 129 e 143) | `GET /inventory/my-movements`, `GET /stock-count/declared-losses`, `GET /stock-count/declared-losses/summary` | `404 NOT_FOUND` nas três (rotas removidas) | A aba de perdas declaradas e "Minhas movimentações" não carregam. Não mostra as linhas de C2 (`count_consumption`) e de C7/C9 como a tela deveria |
| CMV por período (`stock-count/service.ts` linha 420, `schemas/cmv.schema.ts`) | `GET /stock-count/cmv` | `200`, mas o corpo é `{start, end, total, cycles, incomplete}`; a tela espera `seal`, `inexact_days`, `inexact_value`, `days_without_cmv`, `days` e `windows` (formato por dia, do modelo anterior) | O parse do zod falha: a tela não mostra o CMV de C1, C2, C4, C5, C7, C9 e C10, nem o ciclo parcial de C6. Os R$ 140,00 só existem na API |
| Relatório da contagem (`stock-count/schemas/report.schema.ts`) | `GET /stock-count/executions/{id}/report` | `200`, mas com `cycle` e `cycle_status` (chaves: `completeness`, `cut_at`, `cycle`, `cycle_status`, `execution`, `items`, `missing_items`, `returns_not_found`); a tela exige `week` (CMV da semana) | O parse falha por falta de `week`: a seção de CMV do relatório de C1, C4 e C5 não aparece |

A tela de revisão e de pendências da contagem (C11) pode funcionar, mas **não foi executada** nesta rodada (frontend sem dependências instaladas no container e fora do pedido do usuário, que mandou marcar como bloqueado o que depende das telas de CMV e do relatório). Isso vira o "Não verificado" abaixo.

## Suíte completa do backend

Uma rodada, no commit `3c7e0b2`: `cd backend && TEST_DB=local uv run pytest -q` (banco `ristoapp_test` no Postgres local).

| Resultado | Quantidade |
|-----------|------------|
| Passando | **2702** |
| Falhando | **0** |
| Avisos | 1 (`InsecureKeyLengthWarning` do JWT: a chave de teste tem 42 bytes) |
| Tempo | 295,56 s (4 min 55 s) |

A rodada anterior registrada no PROGRESSO (§8.3, item 2), em `464b1fe`, deu 2703. A diferença de 1 teste pode vir dos commits `bb961d7` e `3c7e0b2` (remoção de código sem chamador); não investiguei qual teste saiu.

## Não verificado

- Todas as telas (navegador): ver "Bloqueios de tela". Falta rever C1 a C10 na tela de CMV e no relatório quando o frontend (F1 a F4) for alinhado aos contratos novos.
- C12 a C31 do acordo ficaram fora do pedido (C1 a C11).
- O `downgrade` não foi tocado: nenhuma migração nova nesta tarefa.

## Achados para decisão do usuário

1. **C8:** informar os dados do cenário (preço, quantidade, consumo) ou aceitar a prova do princípio (R$ 12,00 de diferença de preço no CMV). **Decidido em 2026-12-07: prova do princípio aceita.**
2. **C3 e C6:** o acordo registra os valores de uma contagem aceita incompleta (R$ 133,60 e R$ 28,00); o sistema nunca os gera, porque recusa o envio sem os itens (C3, `ITEMS_PENDING`) e marca o ciclo como `incomplete` (C6). O C6 é o que a decisão 115 pede (contagem parcial não fecha CMV). É só uma diferença entre "o que o script simulou" e "o que o sistema deixa fazer".
3. **Frontend:** as três telas acima ainda não conhecem os contratos novos. Já são os itens F1 a F4 da fila.
