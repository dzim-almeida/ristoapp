# Progresso — série da baixa pela contagem e pela etiqueta

_Registro de continuidade. Atualizado em 2026-12-02, depois da Stock-Count 16. Comece por aqui ao retomar a série em outra sessão ou conta._

Fontes de verdade: [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141; §5 com as 29 specs e as dependências), [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), [planejamento](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md) e os links do design em `figma/LINKS-CONTAGEM-E-ETIQUETA.md` (revisões R1 a R20), que está só no checkout da sessão de design e ainda não foi enviado para nenhuma branch; as decisões dele que valem para o backend estão na Revisão 6 do acordo. Processo: skill `series` (fases 5 e 6) e `AGENT.md`.

## 1. Onde está o trabalho

| Item | Valor |
|------|-------|
| Branch da série | `feat/count-and-label`, saída da `chore/count-write-off-analysis` com merge da `develop` (a Contagem ainda não está na `develop`). A Stock-Count 16 foi feita numa sessão na nuvem e enviada para `claude/clever-galileo-vfwppq`, que parte da `feat/count-and-label` (`9ce7e66`): traga-a para a `feat/count-and-label` antes da próxima spec |
| Último commit enviado | `9ce7e66` (Inventory 33) na `feat/count-and-label`; Stock-Count 16 na `claude/clever-galileo-vfwppq` |
| Checkout | `C:/dev/ristoapp`. O trabalho que estava fora de commit (§3) foi commitado nas Inventory 29 e Production 20 |
| Banco de testes da série | `TEST_DB=local` e `TEST_DATABASE_URL=postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5432/ristoapp_test_count`. Na sessão na nuvem: `ristoapp_test_sc16` (o `ristoapp_test` tem a primeira versão da migração `a6c2d9e47b15`, com um CHECK que saiu) |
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
| 9 | Inventory 29 | ✅ `7d4a6d0` |
| 10 | Production 20 | ✅ `67da7c8` |
| 11 | Inventory 33 | ✅ `9ce7e66` (com a revisão da Stock-Count 15, leitura única, em `626bfe2`) |
| 12 | Stock-Count 16 | ✅ commit na `claude/clever-galileo-vfwppq` (pendências e "Validar e baixar"; R14 e R18 incluídas). `downgrade -1` não verificado |
| 13 | Stock-Count 17 | ✅ commit na `claude/clever-galileo-vfwppq` (estorno). `downgrade -1` não verificado |
| 14 | Stock-Count 18 | ✅ commit na `claude/clever-galileo-vfwppq` (relatório e CMV da semana; R19 incluída) |
| 15 | Stock-Count 23 | ✅ commit na `claude/clever-galileo-vfwppq` (CMV por período) |
| 16 | Operational 09 | ✅ commit na `claude/clever-galileo-vfwppq` (lote de etiquetas com PIN no fim, R1 a R3; perdas e movimentações). Revisão 2: separação desativada também no app, sem apagar arquivos |

**Pendências de verificação:** a Inventory 30 registra provas por mutação não feitas e `downgrade -1` não verificado. A última suíte completa anterior à Inventory 30 tinha uma falha em `test_server_commands_trust_the_proxy_headers` só no snapshot; no checkout real ela passa (10 de 10, em 2026-12-01). Suíte completa do backend na Operational 09: 2649 passaram (2026-12-02).

## 3. Trabalho não commitado no checkout (2026-12-02, resolvido)

- **No índice (Inventory 29):** documentos, migração `d1f90a52c6b8_inventory_create_declared_losses.py`, perda declarada (rotas, schemas, serviço) e testes.
- **Fora do índice (Production 20 em andamento):** `production/` (constants, model, repository, errors, public, quantities, routers, schemas, services) e ajustes em `inventory` (`repository`, `public`, `label_uses`, `lots`) e `operational` (`protected`, `reading`).
- **Não perca isso:** não use `git restore`, `checkout --` nem `reset`. Ao retomar, confira com `git status` e `git diff`, termine a Production 20, rode os testes e commite a Inventory 29 e a Production 20 em commits separados.

## 4. Decisões do usuário da sessão de design

Tomadas na sessão de design em 2026-12-01 e aprovadas pelo usuário. Registradas como **Revisão 6** do acordo; as specs que faltam as incluem:

1. **PIN no fim, no aparelho** (revê a 96; 94, 97, 123 e 127 no aparelho): leituras, devoluções e sobras formam uma lista gravada de uma vez, com um nome e um PIN; nada é gravado antes; **tudo ou nada**, e a resposta diz qual etiqueta foi recusada; "Desfazer" vira "Remover". No app nada muda. Pede rota em lote no dispositivo (R1 a R3).
2. **Código digitado** = código do lote + número da porção (R7).
3. **Cancelar OP com perda** usa as cinco causas da 105 (R6).
4. **Leitura única na contagem:** uma rota por execução, sem `item_id`; a etiqueta entra no insumo dela e o deixa contado; insumo fora da contagem é recusado (R17, revê a Stock-Count 15 §6.3).
5. **Conferência e Resultado mantêm** os cartões e as colunas atuais e somam "sem leitura" e "sem diferença" (R14). Excluir um insumo tira o "completa" (R18). A Visão Geral mostra Completa ou Parcial, "Estornada" e a idade da última contagem completa (R19).
6. Telas: R4, R5, R8 a R13, R15, R16 e R20 vão para as specs de frontend.

## 5. Design

| Rodada | Situação |
|--------|----------|
| 1 · Cozinha | ✅ Aprovada (47 frames) |
| 2 · Contagem | ✅ Aprovada (36 frames) |
| 3 · Gerência (Relatório, CMV por período, Perdas declaradas) | 🟡 Entregue em 2026-12-02 (12 frames), aguardando aprovação do usuário |
| 4 · Ajustes (Estoque, Movimentações, Vendas, Rotina, Fichas, Nova Produção, Visão Geral da Produção, menus) | ⬜ Não iniciada |

## 6. Depois do backend e do design

1. Specs de frontend (12), com o Inventário do Figma: Transactions 20, Inventory 32, 34, Tech-spec 19, Production 21, Sales 21, Stock-Count 19, 20, 21, 24, 26 e Operational 10.
2. Roteiro de implementação (skill `spec` §2.7) e sessão de frontend com o gate da skill `series`.
3. Stock-Count 22 (seed, remoção das tabelas de reserva e separação, docs), fechamento da série (skill `series` §9) e um PR para a `develop`.
4. Atualizar o [documento explicativo](./COMO-FUNCIONA-PRODUCAO-E-CONTAGEM.md) e o PDF do cliente, anteriores às Revisões 4 a 6.
5. Com o cliente: P17 (ritmo das vendas), P23 (valores provisórios) e P25 (mais de 1.000 insumos).

## 7. Como retomar

1. Leia este arquivo, o `AGENT.md`, o acordo e os links do design.
2. `git status` e `git log -3` no checkout; confirme o §3.
3. Backend: traga a Stock-Count 16 para a `feat/count-and-label` (§1) e o backend das specs do §2 está pronto; falta a Stock-Count 22 (remove o código e as tabelas da separação, hoje desativada). Siga para o frontend.
4. Design: confira a rodada 3 no Figma, termine-a e peça aprovação; depois a rodada 4.
5. **Limite de uso:** consulte o uso (`get_usage`) antes de cada spec ou rodada. Com **88%** em qualquer janela, pare, commite só o que estiver verde e atualize este arquivo.
