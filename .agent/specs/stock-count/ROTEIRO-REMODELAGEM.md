# Roteiro de implementação — remodelagem da contagem

| Campo | Valor |
|-------|-------|
| Série | Remodelagem da contagem (rotinas arquivadas, nome, cartão por grupo, cozinheiro, corte na finalização) |
| Acordo | [ACORDO-REMODELAGEM-CONTAGEM](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md), decisões 184 a 204 |
| ADR | [ADR-004](../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md), aprovada pelo usuário |
| Branch | `feat/stock-count-remodel` (uma para a série, um commit por spec, PR único para a `develop` no fim) |
| Numeração | Renumerada em 2026-12-21 (Stock-Count 39–48 → 49–58; Inventory 52 → 60 → 65), porque a `develop` concluiu Stock-Count 39 a 41 e Inventory 52 a 59 com os mesmos números. Textos antigos que citem os números 39 a 48 nesta série valem pelos novos. Em 2026-12-25 a Inventory 60 virou 65, porque a `develop` concluiu a Inventory 60 a 64 (ajuste de custo e troca de unidade) |
| Situação | Specs de backend (49 a 53 e Inventory 65) e de frontend (54 a 58) implementadas (2026-12-21). Branch atualizada com a `develop` em 2026-12-25, para o PR único. Falta a verificação ponta a ponta no navegador (§6) |

Este roteiro não cria regra. Ele fixa a ordem, as sessões e a verificação. O detalhe de cada spec está na própria spec.

---

## 1. Passos

Ordem de implementação do backend: **49 → 50 → 51 → Inventory 65 → 52 → 53**. O frontend vem depois do backend que cada spec pede.

| Passo | Spec | Módulo | Camada | Depende de | Sessão |
|-------|------|--------|--------|------------|--------|
| 1 | [Stock-Count 49](./completed/SPEC-49-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) | `stock-count` | Backend + migração | Stock-Count 38 (concluída) | Backend |
| 2 | [Stock-Count 50](./completed/SPEC-50-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) | `stock-count` | Backend | 49 | Backend |
| 3 | [Stock-Count 51](./completed/SPEC-51-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) | `stock-count` | Backend | 50, 49 | Backend |
| 4 | [Inventory 65](../inventory/completed/SPEC-65-GROUP-COUNTABLE-READS-INVENTORY.md) | `inventory` | Backend | Inventory 50 (concluída) | Backend |
| 5 | [Stock-Count 52](./completed/SPEC-52-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) | `stock-count` | Backend + migração | 51, Inventory 65 | Backend |
| 6 | [Stock-Count 53](./completed/SPEC-53-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md) | `stock-count` | Backend + migração de dados | 52, 49 | Backend |
| 7 | [Stock-Count 54](./completed/SPEC-54-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) | `stock-count` | Frontend | 53, 49 | Frontend |
| 8 | [Stock-Count 55](./completed/SPEC-55-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) | `stock-count` | Frontend | 54, 52, 53, 49 | Frontend |
| 9 | [Stock-Count 56](./completed/SPEC-56-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) | `stock-count` | Frontend | 55, 50, 51, 49 | Frontend |
| 10 | [Stock-Count 57](./completed/SPEC-57-FRONT-COOK-COUNT-CARD-STOCK-COUNT.md) | `stock-count` | Frontend | 56, 50, 51 | Frontend |
| 11 | [Stock-Count 58](./completed/SPEC-58-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md) | `stock-count` | Frontend | 56, 51, 54 | Frontend |

Grafo de dependências:

```mermaid
flowchart LR
    SC38[SC 38 concluída] --> SC49[SC 49 dados]
    SC49 --> SC50[SC 50 cozinheiro]
    SC50 --> SC51[SC 51 finalização]
    I50[Inventory 50 concluída] --> I65[Inventory 65 leituras]
    SC51 --> SC52[SC 52 abertura por grupo]
    I65 --> SC52
    SC52 --> SC53[SC 53 arquivo de rotinas]
    SC49 --> SC53
    SC53 --> SC54[SC 54 Visão Geral]
    SC54 --> SC55[SC 55 Nova Contagem]
    SC55 --> SC56[SC 56 progresso por cartão]
    SC56 --> SC57[SC 57 cozinheiro]
    SC56 --> SC58[SC 58 conferência]
    SC54 --> SC58
```

---

## 2. Sessões

Pela skill `series` (fase 5), o backend e o frontend rodam em sessões separadas, coordenadas por mensagens e pelo gate.

| Sessão | Passos | Branch | Regra |
|--------|--------|--------|-------|
| Backend | 1 a 6 | `feat/stock-count-remodel` | Avisa o frontend a cada spec concluída que o destrava |
| Frontend | 7 a 11 | `feat/stock-count-remodel` (mesma branch, commits separados) | Espera o gate do backend: a 54 só começa depois da 53 |

Uma branch, como a série pede. O frontend espera o backend. Se as duas sessões trabalharem juntas na mesma branch, cada uma faz commit só dos próprios arquivos.

---

## 3. Pontos de atenção por passo

**Passo 1 (Stock-Count 49).** É a única spec de backend com migração antes de tudo. Ela adiciona `name`, o responsável no cartão e `archived_at`. A migração é aditiva: nenhuma coluna existente é apagada. Confirmar o `alembic upgrade head` antes de qualquer passo seguinte.

**Passo 2 (Stock-Count 50).** Muda o guarda de rota dos cartões para aceitar `cook`, com a regra de cartão no serviço. Teste de 403 em cartão alheio é obrigatório, e o campo de valor não pode sair para o cozinheiro.

**Passo 3 (Stock-Count 51).** O corte passa para a finalização, com a rolagem gravada nesse momento (decisão 204, confirmada). A spec proíbe a coluna de saldo do corte (P1 da 51). A recontagem por cartão continua obrigatória quando há perda ou ajuste depois do marco (decisão 109, P2 da 51).

**Passo 4 (Inventory 65).** Só leituras públicas novas, sem rota nem migração. É a dependência da 52, e a spec é de outro módulo: ela já está aprovada pelo usuário.

**Passo 5 (Stock-Count 52).** Traz uma migração do CHECK de `scope` com o valor `item_groups`. A parcial fica com grupo de insumo e item único (Leitura A, aprovada). Não há categoria.

**Passo 6 (Stock-Count 53).** É o único passo que **remove código**: serviços, schemas, rotas e testes de rotina, agenda e grupos de contagem. As tabelas, colunas e models ficam (decisão 184 e Pr4). A remoção dos arquivos está autorizada pelo usuário, e só vale para os arquivos listados na §3.1 da spec e os testes da §8. Não apagar nada fora dessa lista. Migração de dados arquiva todas as rotinas com `archived_at`.

**Passo 7 (Stock-Count 54).** Tira as rotinas da Visão Geral e a navegação de grupos de contagem. O nome da contagem aparece nas telas, e o código `CT-NNNN` aparece quando o nome não existe.

**Passo 8 (Stock-Count 55).** "Nova Contagem" com nome obrigatório, completa ou parcial, e responsável em cada cartão. Sem responsável, a contagem não abre.

**Passo 9 (Stock-Count 56).** Progresso por cartão. A finalização do admin só aparece quando todos os cartões foram enviados. O admin pode reatribuir ou assumir qualquer cartão.

**Passo 10 (Stock-Count 57).** A tela do cozinheiro: só o próprio cartão, sem valores, sem PIN, só pelo app (decisão 200).

**Passo 11 (Stock-Count 58).** Conferência e resultado por cartão. A validação continua única e só do admin.

Pontos transversais:
- Mensagens de limitação e de UX são definidas nas specs de frontend (decisão 8). Não as inventar fora delas.
- Commits sem nome de modelo nem linha `Co-Authored-By` com modelo (regra do sistema). O commit `a9d1822` da Stock-Count 53 já tem essa linha: não reescrever o histórico, mas corrigir daqui para frente.

---

## 4. Perguntas antes de implementar

Nenhuma pergunta aberta nas specs. Todas as dúvidas do acordo estão respondidas (D1 a D8). Se a implementação encontrar divergência com a spec, parar e registrar, como a skill `doc` pede.

---

## 5. Pronto quando

| Passo | Pronto quando |
|-------|---------------|
| 1 (49) | Todos os casos da spec 49 passam, `alembic upgrade head` roda do zero, e a suíte inteira do backend passa com `TEST_DB=local uv run pytest` |
| 2 (50) | Casos da 50 passam, incluindo 403 de cartão alheio e a ausência de valores para o cozinheiro. Suíte inteira do backend verde |
| 3 (51) | Casos da 51 passam, incluindo o corte na finalização e a rolagem gravada. Suíte inteira verde |
| 4 (Inventory 65) | Casos da Inventory 65 passam. Suíte inteira do `inventory` verde |
| 5 (52) | Casos da 52 passam, incluindo o escopo `item_groups` e a classificação do fechamento. Suíte inteira verde |
| 6 (53) | Casos da 53 passam. Só os arquivos da §3.1 foram removidos. Nenhuma tabela foi apagada. Suíte inteira verde |
| 7 a 11 (frontend) | Casos de cada spec passam, `npm run test`, `npm run lint` e `vue-tsc -b` verdes, e a verificação do navegador (skill `verify`) quando a spec pedir |

---

## 6. Verificação final ponta a ponta

Com a skill `verify`, depois do passo 11, no banco local:
1. Criar uma contagem completa com nome, e ver o cartão de cada grupo com o responsável.
2. Logado como cozinheiro, ver só o próprio cartão, sem valores, e enviá-lo.
3. Como admin, ver os cartões enviados, reatribuir um cartão e enviar no lugar do responsável.
4. Finalizar a contagem só depois de todos os cartões enviados, e conferir o corte pela rolagem.
5. Validar, e conferir que a validação só confirma o que a finalização gravou.
6. Arquivar: a Visão Geral não mostra rotinas, e as rotas de grupos de contagem respondem 404.
7. Contagem antiga sem nome aparece com `CT-NNNN`.

Não verificado no navegador, se o ambiente não permitir: registrar o motivo, como o `AGENT.md` §7 pede.

---

## 7. Branches e entrega

- Uma branch para a série: `feat/stock-count-remodel`, criada a partir da `develop`.
- Um commit por spec concluída, sem linha de modelo.
- Ao fim da série, um PR único para a `develop`. Sem PR antes disso, a não ser que o usuário peça.
- Antes do PR: `python3 .agent/tools/check_harness.py` sem achados, atualizar `CHANGELOG.md` e `SUMMARY.md` do módulo, e mover as specs para `completed/` (skill `doc`).
