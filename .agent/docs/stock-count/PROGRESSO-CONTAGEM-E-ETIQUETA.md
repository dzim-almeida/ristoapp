# Progresso — série da baixa pela contagem e pela etiqueta

_Registro de continuidade. Atualizado em 2026-12-02 às 08h30. Comece por aqui ao retomar a série em outra sessão ou conta._

Fontes de verdade: [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141; §5 com as 29 specs e as dependências), [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), [planejamento](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md) e os links do design em [`figma/LINKS-CONTAGEM-E-ETIQUETA.md`](./figma/LINKS-CONTAGEM-E-ETIQUETA.md) (revisões R1 a R20). Processo: skill `series` (fases 5 e 6) e `AGENT.md`.

## 1. Onde está o trabalho

| Item | Valor |
|------|-------|
| Branch da série | `feat/count-and-label`, saída da `chore/count-write-off-analysis` com merge da `develop` (a Contagem ainda não está na `develop`) |
| Último commit enviado | `e2cea82` (Inventory 31), igual ao `origin` |
| Checkout | `C:/dev/ristoapp`, **com trabalho não commitado** (§3) |
| Banco de testes da série | `TEST_DB=local` e `TEST_DATABASE_URL=postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5432/ristoapp_test_count` |
| Figma | Arquivo `uQ1EIUdvEy6pG1Uu570cXb`, página nova "RistoApp - Contagem e Etiqueta" (`1504:1190`). As páginas originais não mudam |
| Autorização | O usuário liberou commit e push na `feat/count-and-label`, um commit por spec, sem parar a cada lote; só decisões importantes. Nunca `main`, `develop`, force push, `--no-verify` nem PR |

## 2. Specs de backend (16)

| # | Spec | Situação |
|---|------|----------|
| 1 | Tech-spec 18 | ✅ `5b520f4` |
| 2 | Sales 20 | ✅ `17149ae` |
| 3 | Tech-spec 17 | ✅ `c255a23` |
| 4 | Inventory 28 | ✅ `8730dc2` |
| 5 | Inventory 30 | ✅ `8c1dfc2`, **precisa de revisão** (R1, R2, R3, R7) |
| 6 | Stock-Count 15 | ✅ `18a795c`, **precisa de revisão** (R17) |
| 7 | Stock-Count 25 | ✅ `51c38b9` |
| 8 | Inventory 31 | ✅ `e2cea82` |
| 9 | Inventory 29 | 🟡 **Concluída e não commitada**: spec em `completed/`, arquivos no índice do git (`git diff --cached`) |
| 10 | Production 20 | 🟡 **Em andamento**: spec escrita (`specs/production/SPEC-20-ORDERS-WITHOUT-STOCK-PRODUCTION.md`, Backlog), código em `production/` e partes de `inventory` e `operational` alteradas sem commit; testes e suíte não confirmados. Incluir a R6 (causas da 105 no cancelamento com perda) |
| 11 | Inventory 33 | ⬜ Não escrita |
| 12 | Stock-Count 16 | ⬜ Não escrita; incluir R14 e R18 |
| 13 | Stock-Count 17 | ⬜ Não escrita |
| 14 | Stock-Count 18 | ⬜ Não escrita; incluir R19 |
| 15 | Stock-Count 23 | ⬜ Não escrita |
| 16 | Operational 09 | ⬜ Não escrita; incluir R1 a R3 (leituras em lote com PIN no fim, tudo ou nada) |

**Pendências de verificação:** a Inventory 30 registra provas por mutação não feitas e `downgrade -1` não verificado. A última suíte completa anterior à Inventory 30 tinha uma falha em `test_server_commands_trust_the_proxy_headers` só no snapshot; no checkout real ela passa (10 de 10, em 2026-12-01). Confirmar a suíte completa no HEAD antes do próximo commit.

## 3. Trabalho não commitado no checkout (2026-12-02)

- **No índice (Inventory 29):** documentos, migração `d1f90a52c6b8_inventory_create_declared_losses.py`, perda declarada (rotas, schemas, serviço) e testes.
- **Fora do índice (Production 20 em andamento):** `production/` (constants, model, repository, errors, public, quantities, routers, schemas, services) e ajustes em `inventory` (`repository`, `public`, `label_uses`, `lots`) e `operational` (`protected`, `reading`).
- **Não perca isso:** não use `git restore`, `checkout --` nem `reset`. Ao retomar, confira com `git status` e `git diff`, termine a Production 20, rode os testes e commite a Inventory 29 e a Production 20 em commits separados.

## 4. Decisões do usuário que ainda não estão no acordo

Tomadas na sessão de design em 2026-12-01 e aprovadas pelo usuário. Registrar como **Revisão 6** do acordo e como nota de revisão nas specs já concluídas:

1. **PIN no fim, no aparelho** (revê a 96; 94, 97, 123 e 127 no aparelho): leituras, devoluções e sobras formam uma lista gravada de uma vez, com um nome e um PIN; nada é gravado antes; **tudo ou nada**, e a resposta diz qual etiqueta foi recusada; "Desfazer" vira "Remover". No app nada muda. Pede rota em lote no dispositivo (R1 a R3).
2. **Código digitado** = código do lote + número da porção (R7).
3. **Cancelar OP com perda** usa as cinco causas da 105 (R6).
4. **Leitura única na contagem:** uma rota por execução, sem `item_id`; a etiqueta entra no insumo dela e o deixa contado; insumo fora da contagem é recusado (R17, revê a Stock-Count 15 §6.3).
5. **Conferência e Resultado mantêm** os cartões e as colunas atuais e somam "sem leitura" e "sem diferença" (R14). Excluir um insumo tira o "completa" (R18). A Visão Geral mostra Completa ou Parcial, "Estornada" e a idade da última contagem completa (R19).
6. Telas: R4, R5, R8 a R13, R15, R16 e R20 vão para as specs de frontend.

## 5. Design

**Fechado em 2026-12-03:** as quatro rodadas estão aprovadas pelo usuário. Os links, o registro R1 a R20 e as decisões de tela das rodadas 3 e 4 estão em [`figma/LINKS-CONTAGEM-E-ETIQUETA.md`](./figma/LINKS-CONTAGEM-E-ETIQUETA.md), recriado a partir do Figma.

| Rodada | Situação |
|--------|----------|
| 1 · Cozinha (A a D) | ✅ Aprovada (47 frames) |
| 2 · Contagem (E e F) | ✅ Aprovada (36 frames; valem a F01b e as cópias "b" da leitura única) |
| 3 · Gerência: Relatório, CMV por período e Perdas declaradas (G e H) | ✅ Aprovada em 2026-12-03 (17 frames; o bloco "CMV da semana" segue a G01f) |
| 4 · Ajustes: Estoque e Movimentações (I e J), Vendas (K), Rotina de contagem (L), Produção (M) e menus por papel (N) | ✅ Aprovada em 2026-12-03 (19 frames) |

Lacuna: o texto de R4, R5, R8 a R13, R15, R16 e R20 se perdeu com o arquivo original de links. Os frames aprovados são a fonte para as specs de frontend (§3 dos links).

## 6. Depois do backend e do design

1. Specs de frontend (12), com o Inventário do Figma: Transactions 20, Inventory 32, 34, Tech-spec 19, Production 21, Sales 21, Stock-Count 19, 20, 21, 24, 26 e Operational 10.
2. Roteiro de implementação (skill `spec` §2.7) e sessão de frontend com o gate da skill `series`.
3. Stock-Count 22 (seed, remoção das tabelas de reserva e separação, docs), fechamento da série (skill `series` §9) e um PR para a `develop`.
4. Atualizar o [documento explicativo](./COMO-FUNCIONA-PRODUCAO-E-CONTAGEM.md) e o PDF do cliente, anteriores às Revisões 4 a 6.
5. Com o cliente: P17 (ritmo das vendas), P23 (valores provisórios) e P25 (mais de 1.000 insumos).

## 7. Como retomar

1. Leia este arquivo, o `AGENT.md`, o acordo e os links do design.
2. `git status` e `git log -3` no checkout; confirme o §3.
3. Backend: termine a Production 20, commite a Inventory 29 e a Production 20, aplique a Revisão 6 (§4) e siga a ordem do §2.
4. Design: fechado (§5). As decisões de tela das rodadas 3 e 4 vão para as specs de frontend (§6).
5. **Limite de uso:** consulte o uso (`get_usage`) antes de cada spec ou rodada. Com **88%** em qualquer janela, pare, commite só o que estiver verde e atualize este arquivo.
