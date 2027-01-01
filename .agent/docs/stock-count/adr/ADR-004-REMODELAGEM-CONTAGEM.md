# ADR-004 — Remodelagem da contagem: rotinas arquivadas, nome, cartão por grupo e cozinheiro

| Campo | Valor |
|-------|-------|
| Status | **Proposta** (2026-12-15). Aguarda aprovação do usuário. Os pontos marcados "aguarda usuário" não estão decididos |
| Módulos | `stock_count` (backend e frontend), `inventory` (leitura dos grupos de insumo, sem mudança), `auth` (papel `cook` já existe), `operational` (fora desta série, D6) |
| Decisores | Usuário, na conversa de 2026-12-15 |
| Revisa | [ACORDO](../ACORDO.md) decisões **12** (por execução → por cartão) e **13** (cozinheiro fora da V1). A rotina, que hoje é só ativa ou pausada (`RoutineStatus`), ganha o estado de arquivada. Não revisa a ADR-002 nem a ADR-003 |
| Decisões detalhadas | [Acordo da remodelagem](../ACORDO-REMODELAGEM-CONTAGEM.md) (decisões 184 a 203). Dúvidas D1 a D8 do acordo |

---

## 1. Contexto

O usuário pediu cinco mudanças que tocam a arquitetura, não só a tela:

1. Rotinas saem de uso e são arquivadas, sem apagar nada (decisão 184).
2. Grupos de contagem saem de uso, mas as tabelas ficam (185).
3. Cada grupo de uma contagem tem um responsável, que pode ser cozinheiro (189).
4. O cozinheiro entra no módulo, só para o próprio cartão (190).
5. A contagem tem nome obrigatório e é finalizada pelo admin depois que todos os cartões foram enviados (188, 193).

Os fatos do código (acordo, §1.3):

- **A rotina tem CHECK fixo** em `status` (`active` e `paused`, `routines.py:51`). Arquivar exige mudança de constraint.
- **A execução tem um responsável** (`responsible_id`, `executions.py:163`), e quem mede é só ele (`access.py`, `require_responsible`). Não há responsável por grupo.
- **O cartão já existe** como `StockCountExecutionGroup` (`executions.py:220`): congela o grupo, com `inventory_group_id`. Não tem responsável nem envio próprio.
- **O módulo fecha o cozinheiro** pela constante `MEMBER_ROLES` (`dependencies.py:7`). A regra vale na rota e não há checagem por cartão.
- **A execução não tem nome** (`executions.py:144`). Só o código `CT-NNNN`.

Sem decisão de arquitetura, as mudanças ficam espalhadas: uma regra de permissão na rota, outra na tela, outra no serviço. A ADR fixa onde cada regra mora.

## 2. Decisão

### 2.1. Rotinas arquivadas, sem apagar

1. **Arquivar é um estado, não uma remoção.** A rotina arquivada não gera ocorrência, não aparece em menus nem em listas de telas de operação, e fica acessível só ao admin por consulta direta (para o histórico das contagens que a referenciam).
2. **Mecanismo (aguarda usuário).** Recomendação: **coluna nova `archived_at` anulável**, e `status` continua `active` ou `paused`. Motivo: é aditiva, não muda o CHECK de `status` nem o significado de ativa e pausada, e o estado de arquivada pode ser revertido por `archived_at = NULL` (sem promessa de restauração, decisão 184). Alternativa: novo valor `archived` no CHECK (ver §4).
> **Revisão (2026-12-21) — Stock-Count 53:** a coluna `archived_at` é gravada por uma migração de dados que arquiva todas as rotinas, sem rota de arquivo (a funcionalidade inteira sai das telas); o `downgrade` não faz nada.

3. **Nenhum dado, tabela ou FK é removido.** `routine_id` em `executions` segue com `ondelete=RESTRICT` e a cópia `routine_name` continua (`executions.py:146` a `:147`).

### 2.2. Grupos de contagem fora de uso

1. **Nenhum fluxo novo lê ou grava** `stock_count_groups` nem `stock_count_routine_groups`. A contagem passa a ser pelos grupos de insumo do inventory (186).
2. **Tabelas ficam, sem migração destrutiva.** As rotas e as telas de grupos de contagem saem nesta série (185, resposta do usuário ao D5). Só as tabelas ficam, sem uso.
3. **Os grupos congelados** (`StockCountExecutionGroup`) são a única ligação que as contagens antigas precisam, e seguem como histórico (201).

### 2.3. Cartão com responsável

1. **O cartão é o `StockCountExecutionGroup`.** Ganha `responsible_id` (FK `users.id`, `RESTRICT`), `responsible_name`, `submitted_at` e `submitted_by_name`. Cartões antigos ficam com `responsible_id` nulo e são mostrados como "sem responsável gravado" (201).
2. **Quem mede é o responsável do cartão**, e só ele, admin incluído, como a decisão 12 faz por execução (189). O admin pode assumir qualquer cartão (196, resposta do usuário ao D2). Assumir é uma reatribuição, que gera o evento `assigned` que já existe (`life_cycle.py:29`).
3. **Envio por cartão** (194). O envio marca `submitted_at` no cartão. Não muda o status da execução.
4. **Finalização** (193). Só o admin, e só com todos os cartões enviados. Muda o status da execução para `awaiting_validation`, como o envio faz hoje. O conjunto de estados (`draft`, `in_progress`, `awaiting_validation`, `completed`, `cancelled`) não muda.
5. **Responsável da execução (decidido pelo usuário, D3, 2026-12-15).** A medição fica com o responsável do cartão. Cancelar e enviar (finalizar) a contagem ficam com o admin. O campo `responsible_id` da execução deixa de decidir quem mede.

### 2.4. Papel cozinheiro com acesso por cartão

1. **O guarda de rota deixa de ser uma lista única.** `MEMBER_ROLES` continua para as rotas de execução (criar, iniciar, finalizar, validar, estornar, relatório), que seguem admin e estoquista. As rotas de cartão aceitam `cook`, e a regra "é o responsável do cartão" fica na **camada de serviço** (`services/access.py`), não na tela. Acesso a cartão alheio responde 403 (`CARD_NOT_YOURS`).
2. **Respostas por papel no servidor**, no mesmo padrão da decisão 122 (schemas próprios por papel, sem o campo que o papel não pode ver). O cozinheiro não recebe saldo, esperado, diferença, custo nem o resultado de outros cartões. O estoquista recebe todos os cartões sem valores, como hoje.
3. **Autenticação sem PIN** (Pr2). O cozinheiro usa a sessão do app. O PIN do aparelho (`operational/services/pins.py`) não entra aqui.
4. Revisa a **13** do ACORDO. A decisão 13 já tinha "cozinheiro: fora da V1" como escolha de escopo, e a rota `contagem` no frontend passa a ter `cook` como papel de entrada (a tela do cartão). A ADR-003 §2.6 (item 18) segue valendo para Movimentações e Estoque: o cozinheiro não vê nem uma coisa nem outra.

### 2.5. Nome da contagem

1. **Campo `name`** em `StockCountExecution`, `String(80)`, anulável no banco para contagens antigas. A API exige o campo na criação (188). Sem unicidade e sem valor padrão.
2. **Exibição:** `name` quando existe, senão `CT-NNNN`. A regra mora no serviço que monta a resposta, não em cada tela.

### 2.6. Corte na finalização, levado pelo livro (decisão 204)

O corte acontece apenas quando o admin fecha a contagem (resposta do usuário, D1). É a finalização (193), e não o primeiro envio. Cada cartão é levado ao corte pelo livro: o saldo medido no envio, somado às movimentações do insumo com data do fato (130) entre o envio e o corte. Assim o cartão enviado cedo não precisa ser remedido e não há aviso de "medido depois do corte" antes da validação. Falta de movimento não lançado entre o envio e o corte não aparece nesta contagem; aparece na contagem seguinte, como falta ou sobra. Isso revisa a decisão 144 (corte no primeiro envio, `measurements.py:341`). Método confirmado pelo usuário em 2026-12-20 (Q7).

## 3. Por que essas decisões

- **Arquivar sem apagar** atende ao pedido e não exige a confirmação que o `AGENT.md` §6.2 pede para apagar. Mantém o histórico das contagens que citam a rotina.
- **Cartão como grupo congelado** reaproveita o que já existe e congela o responsável junto com o grupo. Um responsável por cartão, e não por insumo, mantém a mesma unidade que o usuário pediu.
- **Regra por cartão no serviço** é a única forma de o servidor recusar o acesso de quem não é o responsável. A tela só esconde.
- **Finalização do admin** preserva a regra de validação só do admin (decisão 53, mantida pela 114 do acordo da contagem) e dá um ponto único para o corte e o fechamento.

## 4. Alternativas consideradas

| Alternativa | Por que não (ou por que ainda aberta) |
|-------------|---------------------------------------|
| Apagar rotinas e tabelas de grupos | Destrutivo. Pr4 e a decisão 1 pedem o contrário, e a remoção exige confirmação própria |
| Novo valor `archived` no CHECK de `status` | Possível, mas mexe no conjunto de estados existente e na constraint. A coluna `archived_at` é aditiva. **Aguarda usuário** (§2.1) |
| Cozinheiro com acesso por execução, e não por cartão | Dá ao cozinheiro a execução inteira, com saldos. Viola a decisão 4 do acordo da remodelagem (§1.1: vê só o próprio cartão) |
| Admin atribui e envia tudo, sem cozinheiro | Contraria a decisão 4 do usuário |
| Vários responsáveis por cartão | Sem regra que diga quem envia. Um responsável por cartão, como a decisão 12 faz por execução |
| Reabrir contagem ou cartão enviado | Não existe hoje, e a recontagem por cartão cobre a correção (195, 197) |
| Corte no primeiro envio, com aviso de "medido depois do corte" | Rejeitada pelo usuário (D1): gera alertas que não fazem sentido. Corte por cartão, cada um com o seu corte | Mudaria o modelo de ciclo da ADR-003. Não adotada |

> **Revisão (2026-12-31):** por decisão do usuário, o grupo enviado **pode ser reaberto** pelo responsável ou pelo administrador enquanto a contagem não foi finalizada. A linha "Reabrir contagem ou cartão enviado" acima vale só para a contagem finalizada. Ver a [Stock-Count 71](../../../specs/stock-count/completed/SPEC-71-REOPEN-CARD-STOCK-COUNT.md).

## 5. Consequências

### 5.1. Positivas

- Uma única regra de acesso ao cartão, no serviço, testável sem tela.
- Contagens antigas continuam legíveis, sem backfill e sem nome inventado.
- Arquivar rotina não toca no histórico nem no ciclo.

### 5.2. Negativas e limites

- **Três migrações** (rotina, nome e cartão), todas aditivas: coluna nova, coluna anulável e FK. Nenhuma apaga ou reescreve dado. A migração segue a skill `migration`, e cada uma vem numa spec própria.
- **Contrato da API muda** nos pontos do acordo §4. A spec de backend declara as mudanças, e o frontend antigo não funciona com o cozinheiro até a spec de tela dele.
- **Dependência do livro na rolagem.** O saldo levado ao corte depende do livro na data de cada envio (marco por insumo, decisão 108). Correção de movimento depois do envio entra pela data do fato (130) e altera a rolagem. Precisa de teste de caso (ver Q7).
- **Testes novos obrigatórios:** 403 de cozinheiro em cartão alheio, resposta sem campos de valor por papel, finalização bloqueada com cartão pendente, reatribuição de cartão com evento, e isolamento por `company_id` nos cartões.

### 5.3. Divergências com o código atual

| Código hoje | Onde | Decisão | Mudança |
|-------------|------|---------|---------|
| `RoutineStatus` com CHECK `active`/`paused` | `database/model/routines.py:51`, `enums.py:30` | 184 | Coluna `archived_at` (recomendação) |
| Execução sem nome | `database/model/executions.py:144` | 188 | Coluna `name` |
| Responsável único da execução decide a medição | `services/access.py` | 189 | Responsável por cartão. Campo da execução: D3 |
| Cozinheiro fora do módulo | `dependencies.py:7` | 190 | Guarda por rota para cartões, e checagem no serviço |
| Recontagem reatribui a execução | `services/recount.py:99` a `:100` | 195 | Reatribuição por cartão |
| Envio da execução passa para aguardando validação | `services/executions/` (envio) | 193 | Passa a ser a finalização do admin |
| Corte gravado no primeiro envio da execução | `services/measurements.py:341` | 204 | Corte na finalização, com cada cartão levado ao corte pelo livro (rolagem pela diferença a partir do marco, já feita pelo livro; Stock-Count 51) |

Os caminhos foram conferidos em 2026-12-15 e os números de linha valem para esse commit (`develop`). A spec de backend confere de novo antes de editar.

## 6. Dependências

- `stock_count` continua lendo o `inventory` só pelo `public.py`. Os grupos de insumo já são lidos por `count_reads.py` (decisão 186). Nenhuma dependência nova entre módulos.
- `auth` não muda. O papel `cook` já existe em `CompanyRole`.
- `operational` não muda nesta série (D6, decisão 200).

## 7. Como reverter

- **Antes de dados reais:** voltar aos commits anteriores da série. Migrações aditivas podem ser removidas numa migração de reversão, sem apagar dado de contagem.
- **Depois de dados reais:** só com migração nova, sem editar a anterior (AGENT.md §6.3). Arquivar rotina é reversível por `archived_at = NULL`, mas não há restauração planejada (decisão 184).

## 8. Questões

| # | Questão | Situação |
|---|---------|----------|
| Q1 | Mecanismo de arquivo (`archived_at` ou `archived`) | Aprovado: `archived_at` (Stock-Count 49; uso na Stock-Count 53) |
| Q2 | Corte na finalização, levado pelo livro (204) | Confirmada: corte na finalização, sem alertas (D1). Rolagem confirmada (Q7) |
| Q3 | Responsável da execução (D3) | Resolvida: medição com o responsável do cartão; cancelar e enviar (finalizar) com o admin (§2.3, item 5) |
| Q8 | Nome no fechamento (D8) | Resolvida: nome obrigatório em toda contagem nova, inclusive o fechamento (188) |
| Q4 | Quem envia quando o responsável não está disponível (D2) | Resolvida: o admin pode assumir qualquer cartão (196) |
| Q5 | Escopos da parcial (D4) e tela de grupos de contagem (D5) | Resolvidas: grupo e item único (186); telas e rotas de grupos saem nesta série (185) |
| Q6 | Estorno (D7): a referência "decisão 209" não existe no acordo | Resolvida: a regra é a 129 (§2.E do acordo, 197). Nada muda |
| Q7 | Método do corte por rolagem pelo livro (204): saldo do envio mais movimentos com data do fato até o corte | Confirmada em 2026-12-20, com a falta aparecendo na contagem seguinte. Mexe no cálculo do CMV (ADR-003 §2.1, item 3) |

## 9. Atualizações pendentes

Nenhuma atualização de `AGENT.md`, de `rules/` nem de código nesta ADR. Quando aprovada, a ADR pede: revisão da decisão 13 no [ACORDO](../ACORDO.md) e da decisão 12 onde ela se aplica por execução, e o índice do `stock-count` (`specs/stock-count/README.md`) com a série nova.
