# Roteiro de implementação — remodelagem da contagem

| Campo | Valor |
|-------|-------|
| Série | Remodelagem da contagem (rotinas arquivadas, nome, cartão por grupo, cozinheiro, corte na finalização) |
| Acordo | [ACORDO-REMODELAGEM-CONTAGEM](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md), decisões 184 a 204 |
| ADR | [ADR-004](../../docs/stock-count/adr/ADR-004-REMODELAGEM-CONTAGEM.md), aprovada pelo usuário |
| Branch | `feat/stock-count-remodelagem` (uma para a série, um commit por spec, PR único para a `develop` no fim) |
| Situação | Specs de backend (39 a 43 e Inventory 52) e de frontend (44 a 48) escritas e aprovadas. Implementação não iniciada |

Este roteiro não cria regra. Ele fixa a ordem, as sessões e a verificação. O detalhe de cada spec está na própria spec.

---

## 1. Passos

Ordem de implementação do backend: **39 → 40 → 41 → Inventory 52 → 42 → 43**. O frontend vem depois do backend que cada spec pede.

| Passo | Spec | Módulo | Camada | Depende de | Sessão |
|-------|------|--------|--------|------------|--------|
| 1 | [Stock-Count 39](./SPEC-39-NAME-CARD-RESPONSIBLE-ROUTINE-ARCHIVE-STOCK-COUNT.md) | `stock-count` | Backend + migração | Stock-Count 38 (concluída) | Backend |
| 2 | [Stock-Count 40](./SPEC-40-COOK-CARD-ACCESS-SUBMIT-STOCK-COUNT.md) | `stock-count` | Backend | 39 | Backend |
| 3 | [Stock-Count 41](./SPEC-41-FINALIZE-CARD-RECOUNT-ASSIGN-STOCK-COUNT.md) | `stock-count` | Backend | 40, 39 | Backend |
| 4 | [Inventory 52](../inventory/SPEC-52-GROUP-COUNTABLE-READS-INVENTORY.md) | `inventory` | Backend | Inventory 50 (concluída) | Backend |
| 5 | [Stock-Count 42](./SPEC-42-OPEN-BY-ITEM-GROUP-CARDS-STOCK-COUNT.md) | `stock-count` | Backend + migração | 41, Inventory 52 | Backend |
| 6 | [Stock-Count 43](./SPEC-43-ARCHIVE-ROUTINES-REMOVE-COUNT-GROUPS-STOCK-COUNT.md) | `stock-count` | Backend + migração de dados | 42, 39 | Backend |
| 7 | [Stock-Count 44](./SPEC-44-FRONT-OVERVIEW-NO-ROUTINES-STOCK-COUNT.md) | `stock-count` | Frontend | 43, 39 | Frontend |
| 8 | [Stock-Count 45](./SPEC-45-FRONT-NEW-COUNT-NAME-CARDS-STOCK-COUNT.md) | `stock-count` | Frontend | 44, 42, 43, 39 | Frontend |
| 9 | [Stock-Count 46](./SPEC-46-FRONT-CARD-PROGRESS-FINALIZE-STOCK-COUNT.md) | `stock-count` | Frontend | 45, 40, 41, 39 | Frontend |
| 10 | [Stock-Count 47](./SPEC-47-FRONT-COOK-COUNT-CARD-STOCK-COUNT.md) | `stock-count` | Frontend | 46, 40, 41 | Frontend |
| 11 | [Stock-Count 48](./SPEC-48-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md) | `stock-count` | Frontend | 46, 41, 44 | Frontend |

Grafo de dependências:

```mermaid
flowchart LR
    SC38[SC 38 concluída] --> SC39[SC 39 dados]
    SC39 --> SC40[SC 40 cozinheiro]
    SC40 --> SC41[SC 41 finalização]
    I50[Inventory 50 concluída] --> I52[Inventory 52 leituras]
    SC41 --> SC42[SC 42 abertura por grupo]
    I52 --> SC42
    SC42 --> SC43[SC 43 arquivo de rotinas]
    SC39 --> SC43
    SC43 --> SC44[SC 44 Visão Geral]
    SC44 --> SC45[SC 45 Nova Contagem]
    SC45 --> SC46[SC 46 progresso por cartão]
    SC46 --> SC47[SC 47 cozinheiro]
    SC46 --> SC48[SC 48 conferência]
    SC44 --> SC48
```

---

## 2. Sessões

Pela skill `series` (fase 5), o backend e o frontend rodam em sessões separadas, coordenadas por mensagens e pelo gate.

| Sessão | Passos | Branch | Regra |
|--------|--------|--------|-------|
| Backend | 1 a 6 | `feat/stock-count-remodelagem` | Avisa o frontend a cada spec concluída que o destrava |
| Frontend | 7 a 11 | `feat/stock-count-remodelagem` (mesma branch, commits separados) | Espera o gate do backend: a 44 só começa depois da 43 |

Uma branch, como a série pede. O frontend espera o backend. Se as duas sessões trabalharem juntas na mesma branch, cada uma faz commit só dos próprios arquivos.

---

## 3. Pontos de atenção por passo

**Passo 1 (Stock-Count 39).** É a única spec de backend com migração antes de tudo. Ela adiciona `name`, o responsável no cartão e `archived_at`. A migração é aditiva: nenhuma coluna existente é apagada. Confirmar o `alembic upgrade head` antes de qualquer passo seguinte.

**Passo 2 (Stock-Count 40).** Muda o guarda de rota dos cartões para aceitar `cook`, com a regra de cartão no serviço. Teste de 403 em cartão alheio é obrigatório, e o campo de valor não pode sair para o cozinheiro.

**Passo 3 (Stock-Count 41).** O corte passa para a finalização, com a rolagem gravada nesse momento (decisão 204, confirmada). A spec proíbe a coluna de saldo do corte (P1 da 41). A recontagem por cartão continua obrigatória quando há perda ou ajuste depois do marco (decisão 109, P2 da 41).

**Passo 4 (Inventory 52).** Só leituras públicas novas, sem rota nem migração. É a dependência da 42, e a spec é de outro módulo: ela já está aprovada pelo usuário.

**Passo 5 (Stock-Count 42).** Traz uma migração do CHECK de `scope` com o valor `item_groups`. A parcial fica com grupo de insumo e item único (Leitura A, aprovada). Não há categoria.

**Passo 6 (Stock-Count 43).** É o único passo que **remove código**: serviços, schemas, rotas e testes de rotina, agenda e grupos de contagem. As tabelas, colunas e models ficam (decisão 184 e Pr4). A remoção dos arquivos está autorizada pelo usuário, e só vale para os arquivos listados na §3.1 da spec e os testes da §8. Não apagar nada fora dessa lista. Migração de dados arquiva todas as rotinas com `archived_at`.

**Passo 7 (Stock-Count 44).** Tira as rotinas da Visão Geral e a navegação de grupos de contagem. O nome da contagem aparece nas telas, e o código `CT-NNNN` aparece quando o nome não existe.

**Passo 8 (Stock-Count 45).** "Nova Contagem" com nome obrigatório, completa ou parcial, e responsável em cada cartão. Sem responsável, a contagem não abre.

**Passo 9 (Stock-Count 46).** Progresso por cartão. A finalização do admin só aparece quando todos os cartões foram enviados. O admin pode reatribuir ou assumir qualquer cartão.

**Passo 10 (Stock-Count 47).** A tela do cozinheiro: só o próprio cartão, sem valores, sem PIN, só pelo app (decisão 200).

**Passo 11 (Stock-Count 48).** Conferência e resultado por cartão. A validação continua única e só do admin.

Pontos transversais:
- Mensagens de limitação e de UX são definidas nas specs de frontend (decisão 8). Não as inventar fora delas.
- Commits sem nome de modelo nem linha `Co-Authored-By` com modelo (regra do sistema). O commit `a9d1822` da Stock-Count 43 já tem essa linha: não reescrever o histórico, mas corrigir daqui para frente.

---

## 4. Perguntas antes de implementar

Nenhuma pergunta aberta nas specs. Todas as dúvidas do acordo estão respondidas (D1 a D8). Se a implementação encontrar divergência com a spec, parar e registrar, como a skill `doc` pede.

---

## 5. Pronto quando

| Passo | Pronto quando |
|-------|---------------|
| 1 (39) | Todos os casos da spec 39 passam, `alembic upgrade head` roda do zero, e a suíte inteira do backend passa com `TEST_DB=local uv run pytest` |
| 2 (40) | Casos da 40 passam, incluindo 403 de cartão alheio e a ausência de valores para o cozinheiro. Suíte inteira do backend verde |
| 3 (41) | Casos da 41 passam, incluindo o corte na finalização e a rolagem gravada. Suíte inteira verde |
| 4 (Inventory 52) | Casos da Inventory 52 passam. Suíte inteira do `inventory` verde |
| 5 (42) | Casos da 42 passam, incluindo o escopo `item_groups` e a classificação do fechamento. Suíte inteira verde |
| 6 (43) | Casos da 43 passam. Só os arquivos da §3.1 foram removidos. Nenhuma tabela foi apagada. Suíte inteira verde |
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

- Uma branch para a série: `feat/stock-count-remodelagem`, criada a partir da `develop`.
- Um commit por spec concluída, sem linha de modelo.
- Ao fim da série, um PR único para a `develop`. Sem PR antes disso, a não ser que o usuário peça.
- Antes do PR: `python3 .agent/tools/check_harness.py` sem achados, atualizar `CHANGELOG.md` e `SUMMARY.md` do módulo, e mover as specs para `completed/` (skill `doc`).
