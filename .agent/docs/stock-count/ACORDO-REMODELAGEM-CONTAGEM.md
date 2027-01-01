# Acordo — remodelagem da contagem (rotinas arquivadas, nome, cartão por grupo e cozinheiro)

_Última atualização: 2026-12-15 · Status: **em discussão** (fase 0 da série, só documentação). Decisões 184 a 204 registradas. Respostas do usuário às dúvidas D1, D2, D4 a D8 incorporadas (§6). Pendentes: D3 e a confirmação do método do corte (204). Não implementado._

> Esta série remodela a **interface e o fluxo** da contagem. Os dados de medição não mudam. Contrato da API muda nos pontos listados na §2.C e na §2.D, e a ADR que decide a arquitetura é a [ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md).

**Numeração:** começa na **184**, depois da 183 do [acordo dos grupos CMV](./ACORDO-GRUPOS-CMV.md). **Origem:** `[U]` decidida pelo usuário em 2026-12-15 (a conversa desta fase); `[Pr]` premissa que o usuário confirmou; `[P]` proposta deste texto, a ser aceita em bloco; `[D]` dúvida que aguarda o usuário, com três opções e uma recomendação quando houver escolha.

---

## 1. Contexto

### 1.1. O que o usuário decidiu (2026-12-15)

| # | Tema | Decisão |
|---|------|---------|
| 1 | Rotinas | São **arquivadas e esquecidas**: saem de menus, da geração de ocorrências e das telas. Não há restauração planejada. Dados e tabelas ficam no banco, sem uso. **Não se apaga nada nesta série** |
| 2 | Nome da contagem | Obrigatório, texto livre até 80 caracteres, sem exigir nome único, sem sugestão pré-preenchida |
| 3 | Abertura | A contagem só abre pelo botão **"Nova Contagem"**, que pede o nome. A frase "contagem avulsa como única opção" refere-se ao arquivamento das rotinas |
| 4 | Responsável por cartão | Cada grupo de uma contagem tem um responsável, que pode ser cozinheiro. Ele vê só o cartão do próprio grupo, conclui a parte dele e envia o resultado. Finalização e validação pelo admin só aparecem depois que a contagem é finalizada. Muda o contrato da API (papel cozinheiro e permissão por cartão) |
| 5 | Interface | Só a interface muda. Os dados de medição não mudam. Há melhorias de UX nas pendências, na conclusão da medição e nas mensagens de limitação |
| 6 | Histórico | Contagens antigas continuam visíveis, com os grupos de contagem como foram congelados |
| 7 | Contagem parcial | Passa a ser por **grupo de insumo do inventory**, e cada grupo inclui **todos** os seus insumos, inclusive os que não contam no CMV |
| 8 | Mensagens de limitação | Definidas quando a spec de frontend for escrita, conforme a necessidade |
| 9 | Design | **Dispensado.** A ordem do acordo dos grupos (design antes do frontend) fica revista, na §5 do [acordo dos grupos CMV](./ACORDO-GRUPOS-CMV.md) |

### 1.2. Premissas confirmadas pelo usuário

| # | Premissa | Origem |
|---|----------|--------|
| Pr1 | **Finalização:** o admin finaliza a contagem depois que todos os cartões foram enviados. Só então aparecem para ele a finalização e a validação | `[Pr]` |
| Pr2 | **Cozinheiro:** entra pelo login do app, **sem PIN**. O PIN é do aparelho compartilhado e não se aplica à contagem. O estoquista continua vendo todos os cartões | `[Pr]` |
| Pr3 | **Nomes antigos:** contagens sem nome aparecem com o código `CT-NNNN`, sem preenchimento retroativo | `[Pr]` |
| Pr4 | **Tabelas de rotinas e de grupos de contagem** ficam no banco, sem uso. Apagá-las seria migração destrutiva e exige confirmação própria, que não está nesta fase | `[Pr]` |

### 1.3. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A rotina tem `status` com CHECK fixo em `active` e `paused`. Não existe estado de arquivada. Mudar o conjunto exige migração | `backend/src/modules/stock_count/database/model/routines.py:79` e `:51` (`status_valid`); `database/model/enums.py:30` (`RoutineStatus`) |
| F2 | A execução não tem nome. A identificação é `code_number`, exibida como `CT-0042`. `routine_name` é uma cópia gravada da rotina | `database/model/executions.py:144` a `:147`; `constants.py:4` a `:5` (`CODE_PREFIX`, `CODE_MIN_DIGITS`) |
| F3 | A execução tem **um** responsável (`responsible_id`, `responsible_name`). Quem mede é só o responsável efetivo, admin incluído. Iniciar e enviar: o responsável ou o admin. Reatribuir troca a execução inteira | `database/model/executions.py:163` a `:164`; `services/access.py` (`require_responsible`, `require_responsible_or_admin`); `services/executions/life_cycle.py:29` (`reassign`) |
| F4 | O módulo só aceita admin e estoquista: `MEMBER_ROLES = (ADMIN, STOCKIST)`. O papel `COOK` existe em `auth` e está fora da contagem pela decisão 13 do [ACORDO](./ACORDO.md) | `backend/src/modules/stock_count/dependencies.py:7`; `backend/src/modules/auth/database/model.py:26` a `:29` |
| F5 | A execução já congela os grupos: `StockCountExecutionGroup` guarda `group_name`, `position` e `inventory_group_id`. É o "cartão" de hoje, sem responsável próprio | `database/model/executions.py:220` a `:245` |
| F6 | O estorno marca a execução com `reversed_at`, `reversed_by` e `reversal_reason`, e ela fica imutável, com o que gravou como histórico | `database/model/executions.py:183` a `:186`; `services/reversal.py:43` (`reverse`) |
| F7 | A contagem completa usa os grupos de insumo do inventory que contam no CMV. Sem nenhum, recusa com `COUNT_NO_CMV_GROUPS` | `services/composition.py:99`; `errors.py:166` (decisões 180 e L3 do [ACORDO-GRUPOS-CMV](./ACORDO-GRUPOS-CMV.md)) |
| F8 | A recontagem reatribui a execução inteira ao responsável indicado (decisão D2, [Stock-Count 06](../../specs/stock-count/completed/SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md)) | `services/recount.py:99` a `:100` e `:132` a `:133` |
| F9 | Contagem cega: o estoquista não vê saldo esperado, custo nem diferença antes do envio. Depois do envio, vê o resultado, sem valores. Isso vale também para a recontagem | [ACORDO](./ACORDO.md) decisões 2 e 8 |
| F10 | "Nova contagem" já é um botão do cabeçalho da Visão Geral e da linha de rotina. O estoquista também a vê | `frontend/src/features/stock-count/views/StockCountView.test.ts:81` e `:90`; `components/RoutinesTable.vue:217` |
| F11 | A decisão **209** citada na pergunta de estorno **não existe** no acordo: o [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) termina na 178, e o [acordo dos grupos](./ACORDO-GRUPOS-CMV.md) na 183. As regras de estorno estão nas decisões 114 e 129 e na 148 da ADR-003. A regra do estorno da contagem, com a citação da 129, está no bullet "Estorno" da §5.5 de [COMO-FUNCIONA](./COMO-FUNCIONA.md) | `ACORDO-CONTAGEM-E-ETIQUETA.md` (busca por "209": sem resultado); `COMO-FUNCIONA.md:209` |

---

## 2. Decisões

### A. Rotinas e grupos de contagem

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 184 | **Rotinas são arquivadas, não apagadas.** Saem de menus, da geração de ocorrências e das telas. Os dados e as tabelas ficam no banco, sem uso. Nenhuma rotina é removida nesta série. Não há restauração planejada. O mecanismo (novo valor de `status` ou coluna própria) é decidido na [ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md) | `[U]` (1) | Rotina ativa ou pausada (F1) ganha um estado de arquivada |
| 185 | **Grupos de contagem saem de uso.** Nenhum fluxo novo lê ou grava `stock_count_groups` nem `stock_count_routine_groups`. As tabelas e os dados ficam. As **telas e as rotas** de grupos de contagem saem já nesta série (D5, resposta do usuário); só as tabelas ficam (Pr4) | `[U]` (Pr4 e D5) e revisão R2 do [acordo dos grupos](./ACORDO-GRUPOS-CMV.md) | Pendência R2 do acordo dos grupos (ver a Revisão 2 dele) |
| 186 | **Contagem por grupo de insumo do inventory.** Completa: os insumos dos grupos que contam no CMV (180, L3). Parcial: os insumos dos grupos escolhidos, **todos**, inclusive os que não contam no CMV. A parcial **não fecha ciclo**, como hoje (ADR-003 §2.1, item 2). Escopos da parcial: **grupo de insumo e item único** (D4); "categorias" sai e "todos" vira a completa | `[U]` (7) e `[P]` o vínculo com 180 | Substitui a escolha de grupos de contagem da parcial (decisões 115 e 136 do acordo da contagem, no que dizem respeito a grupos de contagem) |

### B. Abertura e nome

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 187 | **"Nova Contagem" é a única forma de abrir contagem.** Pede o nome e o tipo (completa ou parcial, como hoje). Rotina arquivada não gera ocorrência. O fechamento de ciclo também abre por "Nova Contagem", com nome obrigatório, inclusive no fechamento (D8, resolvida em 2026-12-15) | `[U]` (3) e `[P]` a consequência | Ocorrências de rotina (`POST /stock-count/routines/{id}/occurrences`) saem de uso |
| 188 | **Nome obrigatório:** texto livre, de 1 a 80 caracteres depois de aparar espaços. Sem unicidade e sem sugestão pré-preenchida. O identificador continua `CT-NNNN` (F2). Contagens antigas sem nome exibem `CT-NNNN` no lugar do nome, sem preenchimento retroativo | `[U]` (2) e `[Pr]` (Pr3) | Cria um campo novo na execução. A coluna é anulável no banco por causa das contagens antigas; a API exige o campo na criação |

### C. Responsável por cartão e cozinheiro

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 189 | **Cada cartão tem um responsável.** O cartão é o grupo de insumo congelado na execução (F5). O responsável fica gravado no cartão. Quem mede é o responsável do cartão, e só ele (decisão 12 do [ACORDO](./ACORDO.md), aplicada por cartão). O responsável da execução (F3) deixa de decidir quem mede | `[U]` (4) e `[P]` a regra por cartão. Iniciar, cancelar e enviar a contagem (finalização) ficam com o admin (D3, resposta do usuário em 2026-12-15) | Decisão 12 do ACORDO (por execução → por cartão); decisão 13 do ACORDO (matriz de papéis) |
| 190 | **O cozinheiro entra no módulo com acesso restrito.** Vê o nome da contagem, o código `CT-NNNN` e o próprio cartão. Não vê os demais cartões, nem a lista de contagens com outros nomes, nem valores (R$, custo, saldo, esperado, diferença). Entra pelo login do app, sem PIN (Pr2). A regra vale no servidor, na camada de serviço, e não só na tela: acesso a outro cartão responde 403 | `[U]` (4) e `[Pr]` (Pr2) | Revisa a **13** do [ACORDO](./ACORDO.md) ("cozinheiro fora da V1"), e o `MEMBER_ROLES` de F4 |
| 191 | **O estoquista continua vendo todos os cartões**, sem valores e sem validar, como hoje | `[Pr]` (Pr2) e decisão 13 do ACORDO | — |
| 192 | **Antes do envio, o cartão é cego** para o responsável, como a medição do estoquista (F9): sem saldo, sem esperado e sem diferença. **Depois do envio**, mostra "Enviado por [nome] às HH:MM", em só leitura, sem valores. O cozinheiro não vê resultado em nenhum momento | `[U]` (4) e `[P]` a aplicação da decisão 8 do ACORDO | Decisão 8 do ACORDO (contagem cega) |
| 193 | **Finalização pelo admin.** A contagem tem os estados: em andamento (cartões sendo medidos e enviados) → finalizada pelo admin (aguardando validação) → validada. "Finalizar" só aparece para o admin quando **todos** os cartões foram enviados. Com cartão pendente, o botão mostra o motivo e fica desabilitado. A validação só aparece depois da finalização | `[U]` (4) e `[Pr]` (Pr1) | Hoje a passagem para aguardando validação é o envio da própria execução (`POST .../submit` por responsável) |

### D. Envio, corte, recontagem e validação

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 194 | **Envio por cartão.** O responsável envia o próprio cartão. O envio não valida nada e não fecha a contagem. Depois de enviado, o cartão fica em só leitura para o responsável. Correção depois do envio é **recontagem do cartão** (195), não reabertura | `[U]` (4) e `[P]` a regra de não reabrir | Envio hoje é por execução |
| 195 | **Recontagem por cartão.** A recontagem reatribui **o cartão**, e não a execução inteira. Os outros cartões continuam como estão. A conferência é uma só, por contagem, com a tela agrupada por cartão, e a validação é única (tudo ou nada: decisões 52 e 53 do acordo da baixa, mantidas pela 114 do [acordo da contagem](./ACORDO-CONTAGEM-E-ETIQUETA.md)) | `[P]`. Consequência da 189 e da 194 | Revisa o efeito de **D2** (F8) para cartões: a reatribuição deixa de ser da execução inteira |
| 196 | **O admin pode assumir qualquer cartão.** Assumir é reatribuir a si mesmo ou a outra pessoa, com evento `assigned`, e o admin pode enviar o cartão no lugar do responsável. Estoquista e cozinheiro não enviam cartão alheio | `[U]` (D2), com a regra de assumir da decisão 12 | Estende a 12 aos cartões |
| 204 | **Corte na finalização, levado ao corte pelo livro, sem alerta de "medido depois do corte".** O corte é a finalização do admin (193), e não o primeiro envio. Cada cartão é levado ao corte: o saldo medido no envio, somado às movimentações do insumo com data do fato entre o envio e o corte. Assim, o cartão enviado cedo não precisa ser remedido e não gera aviso antes da validação. Falta de movimento não lançado entre o envio e o corte não aparece nesta contagem; aparece na contagem seguinte, como falta ou sobra | `[U]` (D1: o alerta "não faz sentido"; pediu um método que o corte seja efetivo sem esses avisos) e `[P]` o método. **Método confirmado pelo usuário em 2026-12-20** (Q7 da ADR-004). A falta de movimento não lançado entre o envio e o corte aparece só na contagem seguinte | Revisa a **144** (corte no primeiro envio) e o aviso da **119** para cartões; ADR-003 §2.1, item 3 |

### E. Regras que se ajustam ao novo modelo

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 197 | **Cartão já enviado e estorno.** Não existe reabertura de contagem nem de cartão. O estorno de uma contagem validada segue as decisões 114 e 129 (desfaz o livro e volta as etiquetas). A execução fica marcada como estornada e **os cartões e eventos ficam como histórico, só leitura** (F6). Estorno não "desenvia" um cartão. A regra de quem pode estornar não muda | `[P]`, com base em 114, 129 e F6. A referência "decisão 209" não existe (F11): ver D7 | Nenhuma decisão antiga muda. Ver D7 |
| 198 | **L3 mantida com o novo modelo.** Contagem completa sem nenhum grupo que conta no CMV é recusada com `COUNT_NO_CMV_GROUPS`, e a mensagem própria continua. A ordem de validação: nome, depois tipo, depois grupos. Grupo CMV sem insumos não gera cartão | `[U]` (L3, mantida) e `[P]` a ordem e o cartão vazio | L3 do [ACORDO-GRUPOS-CMV](./ACORDO-GRUPOS-CMV.md) (sem mudança de texto) |
| 199 | **Abertura com responsável em todo cartão.** Na tela "Nova Contagem", cada cartão tem um responsável. Sem responsável, a contagem não abre. O admin reatribui depois, pela ação de cartão | `[P]` | Requisito novo |
| 200 | **Contagem só pelo app.** Não aparece no aparelho compartilhado. O cozinheiro usa o app, logado | `[U]` (D6) | Decisão 13 do ACORDO e o aparelho do `operational` |

> **Revisão (2026-12-31), decisões 194 e 197 — reabrir o grupo enviado (decisão do usuário):** "Deve ser possível o autor abrir novamente uma contagem enviada". O responsável do grupo (cozinheiro e estoquista incluídos) reabre o próprio grupo, e o administrador reabre qualquer um, **até a finalização da contagem**. Depois de finalizada, a correção continua sendo pela recontagem (195). O estorno e a contagem finalizada não mudam. Spec: [Stock-Count 71](../../specs/stock-count/completed/SPEC-71-REOPEN-CARD-STOCK-COUNT.md).

### F. Histórico e interface

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 201 | **Histórico preservado.** Contagens antigas continuam visíveis, com os grupos congelados como foram. Não têm nome (Pr3) nem responsável por cartão: o cartão antigo mostra "sem responsável gravado" | `[U]` (6) e `[P]` o texto | — |
| 202 | **Só a interface muda nos dados de medição.** Valores, marcos, etiquetas, pendências e validação não mudam de regra. As mudanças de contrato são as de nome (188), responsável por cartão (189), papel cozinheiro (190), finalização (193) e estado de rotina (184). Mensagens de limitação e melhorias de UX ficam para a spec de frontend (decisão 8) | `[U]` (5, 8) e `[P]` a leitura de "dados de medição" | — |
| 203 | **Sem fase de design.** A série segue para as specs de backend e depois para as de frontend, sem sessão de Figma. Isso revisa a ordem da §5 do [acordo dos grupos](./ACORDO-GRUPOS-CMV.md) (Revisão 2 dele) | `[U]` (9) | Ordem da §5 do ACORDO-GRUPOS-CMV |

---

## 3. Consequências

| Hoje | Depois |
|------|--------|
| Rotinas pausadas ou ativas, com ocorrências geradas | Rotinas arquivadas, fora de menus e da geração (184) |
| Contagem sem nome, identificada por `CT-NNNN` | Contagem com nome obrigatório; antigas seguem com `CT-NNNN` (188) |
| Um responsável mede a execução inteira | Um responsável por cartão, que pode ser cozinheiro (189) |
| Cozinheiro fora do módulo | Cozinheiro com acesso só ao próprio cartão, sem valores (190) |
| Envio da execução passa para aguardando validação | Envio por cartão; finalização do admin quando todos enviaram (193, 194) |
| Recontagem reatribui a execução | Recontagem reatribui o cartão (195) |
| Parcial escolhe grupos de contagem | Parcial escolhe grupos de insumo, com todos os insumos (186) |

---

## 4. Endpoints e códigos de erro (preliminar)

As specs fixam os corpos. Mudanças previstas, sujeitas à aprovação do usuário:

| Recurso | Mudança | Quem |
|---------|---------|------|
| `POST /stock-count/executions` | Exige `name` (1 a 80); `kind` (completa ou parcial) por grupo de insumo | Admin e estoquista |
| `GET /stock-count/executions` e `GET .../{id}` | Campo `name` (nulo para contagens antigas), `code` sempre presente; resposta por papel: o cozinheiro recebe só os próprios cartões | Todos os papéis, por papel |
| Cartão (grupo congelado da execução) | `responsible_id` e `responsible_name` por cartão; `submitted_at` e `submitted_by_name` | Admin, estoquista e responsável do cartão |
| `POST .../cards/{card_id}/submit` (nova) | Envia o cartão | Responsável do cartão |
| `POST .../cards/{card_id}/assign` (nova, reatribui o cartão) | Troca o responsável do cartão | Admin |
| `POST .../submit` (da execução) | Passa a ser a **finalização**: exige todos os cartões enviados | Admin |
| `POST .../validate`, `POST .../reversal` | Sem mudança de regra | Admin |
| Rotinas: arquivo (mecanismo na [ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md) §2.1) | Nova rota de arquivo; `POST /routines/{id}/occurrences` sai de uso | Admin _(Revisão 2026-12-21: a rota de arquivo não existe; a migração arquiva todas as rotinas, Stock-Count 53)_ |
| Grupos de contagem (`/stock-count/groups`) | Rotas e telas saem nesta série (185, D5); as tabelas ficam | Admin |

Erros novos previstos: `COUNT_NAME_REQUIRED`, `COUNT_NAME_TOO_LONG`, `CARD_NOT_YOURS` (403 ao cozinheiro em cartão alheio), `CARD_NOT_SUBMITTED`, `COUNT_NOT_ALL_CARDS_SENT` (finalização com cartão pendente), `CARD_RESPONSIBLE_REQUIRED`. Os nomes são preliminares e seguem a convenção de erros da API.

---

## 5. Mapeamento das specs (proposta, sujeita às dúvidas)

Sem fase de design (203). Ordem pelas dependências. Cada spec aparece só depois de aprovada pela skill `spec`, uma por vez.

| Ordem | Spec | Camada | Conteúdo | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 1 | Stock-Count 49 | Backend + migração | Nome da contagem; responsável por cartão; estado de rotina arquivada; migrações não destrutivas | 184, 188, 189 | — |
| 2 | Stock-Count 50 | Backend | Papel cozinheiro no módulo: acesso por cartão no serviço, respostas por papel, envio por cartão | 190 a 192, 194 | 1 |
| 3 | Stock-Count 51 | Backend | Finalização pelo admin, recontagem por cartão, reatribuição de cartão | 193, 195, 196 | 2 |
| 4 | Stock-Count 52 | Backend | Contagem completa e parcial por grupo de insumo; abertura com "Nova Contagem"; L3 e cartão vazio; ocorrências de rotina fora de uso | 185, 186, 187, 198, 199 | 1, 3 |
| 5 | Stock-Count 53 | Backend | Arquivo de rotinas; remoção das rotas e telas de grupos de contagem (185); histórico preservado | 184, 185, 201 | 4 |
| 6+ | Specs de frontend | Frontend | Cada uma depois da sua de backend. Sem Figma; mensagens de limitação definidas nelas (decisão 8) | 187 a 202 | backend correspondente |

Os números das specs são provisórios e serão confirmados quando a fase 2 começar, depois da aprovação deste acordo.

---

## 6. Dúvidas para o usuário

Cada dúvida traz as opções, com a recomendação em primeiro lugar.

### D1. Corte da contagem com envio por cartão

**Resposta do usuário (2026-12-15):** o alerta "medido depois do corte" não faz sentido. Pediu um método que torne o corte efetivo sem esses avisos. Registrado na decisão **204** (corte na finalização, levado ao corte pelo livro). O método depende de confirmação (Q7 da ADR-004). **Complemento (2026-12-15):** o corte acontece apenas quando o admin fecha a contagem. Registrado na decisão 204.

O corte é o primeiro envio da contagem de fechamento (decisão 144 do [ACORDO-CONTAGEM-E-ETIQUETA](./ACORDO-CONTAGEM-E-ETIQUETA.md) e `measurements.py:341`). Com envio por cartão, os itens de cada cartão são medidos em horas diferentes. Hoje a decisão 119 já avisa "insumo recontado depois do corte" como aviso.

1. **(Recomendado) Corte no primeiro envio de qualquer cartão.** Mantém a 144 e o código como estão. Os cartões enviados depois geram o aviso de "medido depois do corte", em volume alto se a equipe medir em dias diferentes.
2. Corte na **finalização** pelo admin. Revisa 144 e 119. Lançamentos entre o envio de um cartão e a finalização ficam no ciclo seguinte, mas o saldo do cartão enviado cedo foi medido antes deles, o que pode distorcer o CMV.
3. Corte **por cartão**. Cada grupo tem o seu corte, e o ciclo só fecha quando todos têm. Mais preciso, mas muda o modelo de ciclo da ADR-003.

### D2. Quem envia um cartão quando o responsável não está disponível

**Resposta do usuário (2026-12-15):** o próprio admin pode assumir qualquer cartão. Decisão **196**.

1. **(Recomendado) O admin reatribui o cartão** a outra pessoa (cozinheiro ou estoquista) pela ação de cartão, que grava evento de reatribuição. Usa o mecanismo que já existe (`assigned`).
2. O admin envia o cartão no lugar do responsável. Abre exceção à decisão 12 (só o responsável mede).
3. O estoquista pode enviar qualquer cartão. Amplia o papel dele.

### D3. O responsável da execução

**Resposta do usuário (2026-12-15):** a medição fica com o responsável pelo cartão. Cancelar e enviar a contagem (a finalização) ficam com o admin. Registrado na decisão 189.

Hoje `responsible_id` da execução decide quem mede (F3). Com o responsável no cartão, o campo da execução perde essa função.

1. **(Recomendado) O campo sai da regra de medição.** Iniciar e cancelar passam a ser por papel (admin e estoquista), e o campo fica só como "quem criou", para histórico. Migração não destrutiva.
2. O campo continua como **responsável geral**, que pode iniciar e enviar a contagem, além dos cartões.

### D4. Escopos da contagem parcial

**Resposta do usuário (2026-12-15):** "Pode manter apenas grupos e insumos únicos." Registrado na decisão **186**: a parcial fica com **grupo de insumo** e **item único**. "Categorias" sai. "Todos" vira a completa.

A decisão 7 fixa a parcial por grupo de insumo. Hoje a contagem avulsa também aceita "todos", "categorias" e "itens" (lista de telas da §3.1 do [ACORDO](./ACORDO.md), item 4, "Contagem avulsa").

1. **(Recomendado) Só grupo de insumo.** "Todos" vira a completa; "categorias" e "itens" saem da tela.
2. Manter "itens" para o admin corrigir um insumo sozinho (a contagem corretiva já cobre esse caso). Os outros dois saem.
3. Manter os quatro escopos.

### D5. Botão "Gerenciar grupos" e a tela de grupos de contagem

**Resposta do usuário (2026-12-15):** "Pode sumir já." Registrado na decisão **185**: telas e rotas de grupos de contagem saem nesta série. As tabelas ficam.

A decisão 185 tira os grupos de contagem de uso, mas as telas ainda existem até a série seguinte.

1. **(Recomendado) Esconder de menus e cabeçalhos nesta série.** A rota continua acessível por link, só para o admin, até a remoção.
2. Manter visível até a série seguinte.
3. Remover já nesta série.

### D6. Contagem no aparelho compartilhado

**Resposta do usuário (2026-12-15):** "Não, só pelo app." Registrado na decisão **200**.

A decisão 200 deixa a contagem fora do aparelho. O cozinheiro com cartão só usa o app.

1. **(Recomendado) Fora nesta série.** O aparelho continua com leitura e devolução de etiqueta, como hoje.
2. Entrar no aparelho com o cartão, usando o PIN do aparelho. Amplia o escopo do `operational`.

### D7. Regra de estorno citada como "decisão 209"

**Resposta do usuário (2026-12-15):** "Me explique qual é essa regra." Explicação: o admin estorna a contagem inteira, com senha (decisão 129, em `COMO-FUNCIONA.md` §5.5). As etiquetas que a contagem baixou voltam a "Guardada". As que ela devolveu voltam a "Usada". O estorno recusa se uma contagem posterior já baixou algum insumo, se uma etiqueta devolvida já foi lida de novo ou descartada, ou se um lote ficaria negativo. A decisão 114 mantém a regra de estorno da baixa, e a 148 datar o estorno em ciclo já validado. Não há decisão 209: a regra que o acordo usa é a 129. Nada muda.

A pergunta cita a decisão 209 do [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md), que não existe (F11). A regra que vale hoje está nas decisões 114 e 129 e na 148 da ADR-003. A dúvida é se a referência era a 114/129 ou se há uma decisão 209 que não foi registrada.

1. **(Recomendado) As decisões 114, 129 e 148 valem**, como registrado na §2.E (197). Nada muda.
2. Há uma regra nova que o usuário tem em mente. Pedir o texto dela para registrar.

### D8. Nome da contagem de fechamento

**Resposta do usuário (2026-12-15):** toda nova contagem tem nome obrigatório na abertura, inclusive o fechamento. Decisão **187** confirmada. Opção sem nome no fechamento descartada.

A decisão 187 pede nome também para a contagem de fechamento de ciclo.

1. **(Recomendado) Nome obrigatório em todas as contagens**, inclusive fechamento. Regra única, mais fácil de explicar.
2. Fechamento com nome gerado pelo sistema (ex.: "Fechamento semana 50"). Contraria a decisão 2 do usuário (sem sugestão pré-preenchida), e por isso não é recomendado.

---

## 7. Pontos pendentes

| # | Ponto | Situação |
|---|-------|----------|
| P1 | Mecanismo de arquivo da rotina (status `archived` ou coluna) | Na [ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md), aguarda aprovação |
| P2 | Migração que muda o CHECK de `status` e adiciona o nome e o responsável por cartão | Não escrita. Vai para a Stock-Count 49, com a skill `migration` |
| P3 | Mensagens de limitação | Definidas na spec de frontend (decisão 8) |
| P4 | Remoção das telas e rotas de grupos de contagem | Nesta série (185, D5). Só as tabelas ficam |
| P5 | Apagar tabelas de rotinas e de grupos | Fora desta série. Exige confirmação própria (Pr4) |
| P6 | Método do corte por rolagem pelo livro (204) | Confirmado pelo usuário em 2026-12-20 (Q7). Falta entre o envio e o corte aparece na contagem seguinte |
| P7 | Responsável da execução (D3) | Aguarda escolha do usuário |
| P8 | Mecanismo de arquivo da rotina (ADR-004 §2.1) | Aguarda aprovação |

---

## 8. Fora do escopo (registrado)

- Apagar rotinas, tabelas ou dados (Pr4 e decisão 1).
- Restaurar rotinas arquivadas (decisão 1).
- Contagem no aparelho compartilhado (200, D6: só pelo app).
- Remover as tabelas de grupos de contagem e de rotinas (Pr4). Telas e rotas de grupos saem nesta série (185).
- Reabertura de contagem ou de cartão (197).
- Mudanças no cálculo de CMV, de ciclo ou de baixa. Os dados de medição não mudam (202).
