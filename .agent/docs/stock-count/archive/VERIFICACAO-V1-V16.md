# Verificação ponta a ponta — Contagens (`stock-count`), V1 a V16

> **Arquivado em 2026-12-10.** Verificação já concluída. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [SUMMARY.md](../SUMMARY.md).

_Feita em 2026-11-26 pela sessão de verificação (skill `verify`), a pedido da sessão orquestradora. Roteiro: [`ROTEIRO-IMPLEMENTACAO.md` §4](../../../specs/stock-count/ROTEIRO-IMPLEMENTACAO.md)._

## Resumo

| Resultado | Fluxos |
|-----------|--------|
| ✅ | V1 a V15 (15) |
| ❌ (parcial) | V16: sem rolagem horizontal da página em nenhuma tela, mas o responsivo das anotações dos frames 13, 20 e 26 **não foi implementado** (pendência conhecida, decisão do usuário) |
| Não verificado | nenhum fluxo inteiro; itens pontuais listados no fim |

Dois achados no módulo, corrigidos com teste (Stock-Count 11, revisões 3 e 4). Nenhum achado em outro módulo, no contrato da API, em segurança ou no isolamento de tenant.

## Ambiente

- Sessão na nuvem, sem Docker: Postgres 16 do sistema (`ristoapp_dev`, só local; destino conferido antes da migração), `alembic upgrade head` até `5a09cf00f85f`. Backend `fastapi dev` em `127.0.0.1:8000`; frontend Vite no host em `127.0.0.1:5173` com `VITE_API_BASE_URL=http://localhost:8000` (equivale à opção A da skill `verify`).
- Navegador: Chromium + Playwright pré-instalados, dirigidos por scripts no scratchpad (fora do repositório), com registro de console, rede e do JSON de toda resposta `/api/v1`. Fuso do navegador `America/Sao_Paulo`.
- Commit verificado: `a5c506e` (e as correções desta sessão por cima).
- O worker da sessão reiniciou no meio (depois do V7): Postgres, backend e Vite foram religados; os dados ficaram no disco e a verificação seguiu do V8.

## Contas e dados (fictícios)

- Empresa A "Cantina Teste Contagem": admin `admin.contagem@example.com`, estoquistas `estoquista.contagem@example.com` e `estoquista2.contagem@example.com`, cozinheiro `cozinheiro.contagem@example.com`. Empresa B "Bistro Teste B": admin `admin.empresab@example.com`.
- Admins pelo `POST /auth/register` (API, não a tela de cadastro); funcionários pelo `POST /team/members` com troca da senha provisória pelo desafio do login. Senha de sessão gerada no scratchpad, **não registrada**. As contas e os dados **ficam no banco local**.
- Insumos com saldo, custo e embalagens (Fardo 12, Caixa 24, Peça 4 kg, Caixa 12 L, Saco 25 kg, Pacote 5 kg), um insumo inativado, 1.000 insumos "Granel Teste" (para o limite), grupos, rotinas e movimentações pela API.
- **Atalhos de dados só no banco local:** `starts_on` de duas rotinas recuado (para criar atraso) e duas linhas manuais em `sale_postings` (para o aviso de vendas). Nenhuma escrita fora do `ristoapp_dev`.

## Fluxos

| # | Fluxo | Esperado | Resultado | Evidência |
|---|-------|----------|-----------|-----------|
| V1 | Admin cria grupo, adiciona 5 insumos em lote, reordena por seta e por arrastar, recarrega; insumo inativado depois | Ordem persiste; inativo bloqueia com "Insumo inativo: remova para salvar" | ✅ | `POST 201`; seta e arrastar mudaram a ordem; `PATCH 200`; ao recarregar, mesma ordem. Com o insumo inativado: texto na tela, "Salvar" desabilitado mesmo com o formulário alterado, nenhuma escrita; pela API, `422 GROUP_ITEM_INACTIVE` |
| V2 | Rotina semanal (segunda, 08:30) com dois grupos que repetem um insumo | Prévia das três próximas segundas e "N únicos · M repetidos"; modalidade trava depois da primeira contagem | ✅ | "Próximas ocorrências: Seg 30/11 · Seg 07/12 · Seg 14/12"; "2 grupos · 8 insumos únicos · 1 insumo aparece em mais de um grupo e é contado uma vez."; 3 chamadas de prévia, `POST 201`. Trava conferida na rotina diária do V3: rádios desabilitados com "Modalidade travada..." e `PATCH` → `409 ROUTINE_MODALITY_LOCKED` |
| V3 | "Iniciar" a ocorrência de hoje com clique duplo e em duas abas | Uma execução; a segunda recebe a mesma; outra data bloqueada | ✅ | Clique duplo gerou **um** `POST` (`201`, CT-0001); a outra aba recebeu `200` com o mesmo id; as duas abriram o mesmo progresso. Com a contagem aberta: `can_start=false`; outra data → `422 OCCURRENCE_INVALID_DATE`; a mesma data → `200` com a mesma CT-0001 |
| V4 | Estoquista mede em contagem **cega**: embalagem, zero, rede cortada, duas abas | Sem saldo, custo ou diferença na tela **e no JSON**; "Salvando…", "Salvo às…", "Erro ao salvar"; conflito com aviso e valor atual | ✅ | Nenhuma chave de valor (`expected`, `cost`, `difference`, `value`…) em nenhuma resposta `/stock-count` do estoquista; a tela só diz "Sem saldo na tela". Digitação rápida "12⌫" → **1** `PATCH` (600 ms, `version` 1) com `package_id`; zero → "Zero informado"; duas parcelas (5 L + 1 Caixa 12) → total 17 L. Rede cortada → "Erro ao salvar", "Não foi possível salvar esta medição. Verifique a conexão." e "Tentar novamente", que salvou ao voltar a rede. Segunda aba com versão velha → `409 ITEM_VERSION_CONFLICT`, aviso "Este item foi alterado por outra pessoa..." e "Entendi" trouxe o valor atual |
| V5 | Enviar com itens pendentes; depois sem pendentes | Diálogo "Há itens sem medição" com os nomes; "Enviada"; admin vê "Conferir contagem" | ✅ | Na avulsa do estoquista (CT-0004): diálogo com "Acucar Refinado Teste · Sem medição", **nenhuma** chamada a `/submit`; "Ver itens pendentes" levou à aba de pendentes; depois `submit 200`, "Contagem enviada." e "Aguardando validação"; o admin vê "Conferir contagem" |
| V6 | Entrada e saída no mesmo insumo durante a contagem (saldo volta ao mesmo valor) | Item "Movimentado"; "Validar contagem" desabilitado até decidir | ✅ | Compra e perda de 2 L no Leite (saldo 12 → 12); na conferência: selo "Movimentado", aviso "1 item teve movimento durante a contagem · Falta decidir 1 de 1.", botão desabilitado e o rodapé "0 de 1 item movimentado revisado..." |
| V7 | Pedir recontagem trocando o responsável | Volta ao novo responsável só com o item pendente; rodada anterior em "Ver rodadas anteriores"; na cega sem diferença | ✅ (depois das correções) | Pela gaveta "Itens movimentados": `recount 200` com `responsible_id` do segundo estoquista; progresso "3 de 4", "Recontagem pedida. A contagem voltou para Davi Teste Estoque."; o novo responsável vê só o Leite em "Pendentes", sem nenhuma chave de valor; a gaveta de rodadas mostra "Rodada 2 · Em vigor" e "Rodada 1 · Substituída". **Achados 1 e 2** (abaixo), corrigidos e verificados de novo na CT-0007 |
| V8 | Validar com uma causa escolhida e as outras sem | `Concluída`; sem escolha vira "Não identificada"; escrita depois → `409` | ✅ | `validate 200` com `breakage` para o Refrigerante e `unidentified` para Água e Queijo (o Leite, sem divergência, sem causa); "Contagem validada." e o resultado. Depois: `PATCH` da medição, `recount`, `cancel`, `exclude` e `assign` → `409 EXECUTION_STATUS_INVALID`. **Observação:** um segundo `POST /validate` responde `200` sem mudar nada (idempotência prevista na Stock-Count 06, §6 passo 1 / T15) |
| V9 | Resultado como admin e como estoquista | Admin com R$ e causa; estoquista com esperado, físico, diferença e acuracidade, **sem R$ nem custo** (JSON também) e com "Ajustar estoque" | ✅ | Admin: cartões em R$ e a coluna de causa ("Quebra", "Não identificada"). Estoquista: cartões "Acuracidade · Com divergência · Contados · Excluídos", tabela sem valor nem causa, o aviso "Valores em R$ e custos aparecem só para o administrador." (previsto na Stock-Count 12 §3; o único "R$" da tela) e o JSON só com `expected` e `difference` (sem `estimated_value`, `cost_missing`, `*_value`). Três "Ajustar estoque" para os dois papéis |
| V10 | "Ajustar estoque" de um item com falta | Movimentações em Ajuste, "Retirar", insumo, quantidade e "Contagem CT-NNNN"; o saldo só muda ao confirmar; `stock_movements` igual antes e depois da validação | ✅ | `stock_movements`: **16** antes da validação, **16** depois, **16** depois do clique (nenhuma escrita: só `GET`), **17** só depois de "Confirmar ajuste". Link `?novo=ajuste&insumo=…&sentido=reducao&quantidade=48&motivo=Contagem+CT-0001`; painel "Nova Movimentação" com Ajuste, "Retirar", "Refrigerante Lata Teste", 48 e "Contagem CT-0001" (estoquista); `POST /inventory/movements 201` com `stock_adjustment`/`decrease` |
| V11 | Vendas lançadas até dois dias antes do início; depois até a véspera | Aviso "As vendas estão lançadas só até {data}" com "Lançar vendas"; com um dia não mostra | ✅ | Contagem iniciada em 26/11: com `posted_until` 24/11, "As vendas estão lançadas só até 24/11" e "Lançar vendas"; com 25/11, nenhum aviso. Sem venda nenhuma, "Nenhuma venda foi lançada ainda" |
| V12 | "Contagem corretiva" de uma contagem concluída | Rascunho avulso ligado; a original mostra "corrigida por CT-NNNN" e perde o botão | ✅ | Diálogo com os 4 itens; "Marcar com divergência" deixou os 3 divergentes; `corrections 201` → CT-0002 em rascunho, origem "Corrige CT-0001"; a original: "Esta contagem foi corrigida por CT-0002..." com "Ver CT-0002" e sem o botão; segunda corretiva → `409 ALREADY_CORRECTED` |
| V13 | Avulsa por grupos, categorias, itens e todos, como admin e estoquista | Resumo deduplicado; aviso de inativos; acima de 1.000 bloqueia; estoquista só para si, cega | ✅ | Grupos: "8 insumos únicos" e "1 insumo aparece em mais de um grupo e entra uma vez."; categoria: 4; itens: 2; todos: 10; grupo com inativo: "1 insumo inativo fica de fora."; com 1.000 a granel: "1.001 insumos" e "A seleção passa de 1.000 insumos...", "Iniciar contagem" desabilitado e `POST` → `422 SELECTION_TOO_LARGE`. Admin salvou rascunho aberto para outro responsável (CT-0003). Estoquista: responsável e modalidade travados; criou cega para si (CT-0004); pela API, outro responsável ou `open` → `403 EXECUTION_ACTION_FORBIDDEN` |
| V14 | Rotina com três dias sem contagem: atrasada, cancelar o dia, pausar | "Atrasada · +N não realizadas" em vermelho; cancelar o dia a tira de atrasada; pausada sem ocorrências | ✅ | Rotina semanal com início recuado: "Seg 23/11 · Atrasada · +2 não realizadas" em `rgb(220, 38, 38)`; "Cancelar o dia" → "Seg 23/11/2026 · Ocorrência atrasada", motivo obrigatório (botão desabilitado sem ele), `201`; a linha passa a "Seg 30/11"; pausar → "Pausada" e "—". **Observação** (abaixo) sobre a rotina diária |
| V15 | Papéis e tenant | Cozinheiro sem "Contagem" e `403`; estoquista levado à Visão Geral nas telas de grupo e rotina; empresa B `404` | ✅ | Cozinheiro: sem o item no menu; quatro URLs → "Acesso negado"; **37 de 37** rotas `/stock-count` → `403 FORBIDDEN_ROLE`. Estoquista: criar e editar grupo, criar e editar rotina e a conferência → `/contagem`; sem "Novo grupo" nem menu de linha; 11 rotas do admin → `403`. Empresa B: todas as rotas com ids da A → `404` (`GROUP_`, `ROUTINE_`, `EXECUTION_NOT_FOUND`), listas e Visão Geral vazias, `responsibles` só com o próprio admin, prévia com grupo da A → `422 SELECTION_INVALID`; a rotina da A seguiu ativa |
| V16 | 768 e 390 px nas telas principais | O que os frames 13, 20 e 26 descrevem; sem rolagem horizontal da página | ❌ parcial | **Nenhuma** das 11 telas rola a página na horizontal em 1280, 768 ou 390 (`scrollWidth` = largura). As adaptações das anotações estão em boa parte ausentes: lista em "Responsivo pendente" |

### Console e rede

- Sem erros de console nem respostas 4xx/5xx inesperadas em todos os fluxos, exceto: o `401` do `POST /auth/refresh` ao abrir `/login` sem sessão (esperado); o `ERR_INTERNET_DISCONNECTED` simulado no V4; e os três `409 RESULT_NOT_AVAILABLE` do achado 1 (corrigido).
- Sem chamadas repetidas: uma escrita por rajada de digitação, uma por clique duplo em "Iniciar", três prévias da rotina para quatro mudanças.
- **Payloads da contagem cega e do estoquista:** varridos recursivamente; nenhuma chave de saldo, custo, valor ou diferença na cega; no resultado do estoquista só `expected` e `difference` (a decisão 13 permite), nenhuma de valor.

## Achados

| # | Onde | Fluxo | Esperado × observado | Teste que reproduz | Situação |
|---|------|-------|----------------------|--------------------|----------|
| 1 | `frontend/src/features/stock-count/views/ReviewView.vue` | V7 | Depois de "Pedir recontagem" (e de "Cancelar contagem") na conferência, a invalidação da ação relia `/result`, `/result/summary` e os movimentados enquanto a execução ainda estava como `awaiting_validation` no cache: três `409 RESULT_NOT_AVAILABLE` no console antes de ir ao progresso | `views/ReviewView.test.ts`: "does not read the result again once the recount takes the count back to in progress", "...once the count is cancelled" e "keeps the review and the recount dialog with the error when the recount fails" | Corrigido: as consultas usam `reading` (desligado durante a ação; volta se ela falhar); verificado de novo no navegador (CT-0007: só `GET` do item, `recount`, `responsibles` e a execução). Stock-Count 11, Revisão 3 |
| 2 | `frontend/src/features/stock-count/components/RoundsDrawer.vue` | V7 | A gaveta "Ver rodadas anteriores" mostrava "12 l" e "5 l"; o resto da tela mostra "12 L" | `components/ReviewDialogs.test.ts`: "shows each part with the unit label of the screen" | Corrigido com `UNIT_LABELS`; verificado de novo ("12 L", "9 L"). Stock-Count 11, Revisão 4 |

### Observações (sem correção; decisão do usuário ou sugestão)

1. **Rotina diária atrasada (V14):** a linha mostra "Qua 25/11 · Atrasada · +2 não realizadas", mas "Cancelar o dia" e "Iniciar" agem sobre **hoje** (o diálogo diz "Qui 26/11/2026 · Ocorrência de hoje"), porque `startable_date` é "a de hoje ou a atrasada" e hoje vence (Stock-Count 03, `RoutineListOut`; Stock-Count 09 D6). Cancelar hoje faz a atrasada virar "não realizada". Conforme as specs, mas a rotina diária nunca deixa iniciar nem cancelar a atrasada mostrada na linha. Vale decidir se a ação deve mirar a atrasada.
2. **Tabela de rotinas em 1280 px:** com nomes longos de responsável (o avatar mais 128 px de nome), a tabela fica 36 px maior que o cartão e a coluna de ações (⋮) aparece cortada até rolar; o frame 1 não corta. Com nomes curtos cabe. Sugestão: reduzir o `max-w` do nome ou deixar o avatar só a partir de `xl`.
3. **Avulsa acima de 1.000:** "Salvar rascunho" continua habilitado (a spec 09 só desabilita "Iniciar"); o clique gera `422 SELECTION_TOO_LARGE` e a mesma mensagem aparece duas vezes. Sugestão: desabilitar também o rascunho.
4. **Medição com `groupId` que não é da execução** (URL digitada): mostra "Contagem não encontrada", sendo o grupo o que não existe.
5. **Item fora da recontagem:** durante a rodada 2, os itens já enviados continuam editáveis na tela; a API recusa com `ITEM_NOT_EDITABLE` e a tela relê (como a Stock-Count 10 §10 prevê). Sugestão: mostrá-los só leitura.
6. **Texto do progresso da avulsa e da corretiva:** "Abra um grupo para medir os insumos. A ordem segue a da rotina." aparece também sem rotina.

## Divergências já conhecidas (confirmadas como descritas)

| Divergência | Confirmação |
|-------------|-------------|
| `ResultItem` sem `version` | A conferência faz `GET .../items/{id}` antes de `recount` e de `exclude` (rede do V7 e da reverificação) |
| Causas nulas até o envio | O `validate` mandou todos os divergentes, os sem escolha como `unidentified`; o item sem divergência ficou sem causa |
| Papel do responsável fora do `ExecutionOut` | As fichas mostram só o nome (o frame tem "Estoquista" embaixo) |
| `BaseInput` sem `time`/`date` | "Horário previsto" é um campo de texto com máscara ("08:30") |
| Responsivo não feito | Confirmado; detalhes abaixo |
| `figma/REVISOES-DAS-SPECS.md` | Existe, e o link do roteiro (`../../docs/stock-count/figma/REVISOES-DAS-SPECS.md`) aponta para ele |

## Fidelidade visual (skill `design` §3 e §5)

- Fonte: Figma MCP, arquivo `uQ1EIUdvEy6pG1Uu570cXb`, frames de 1280 px de largura (conferido no `get_screenshot`: 1280 × 873 a 1280 × 1761). Comparação lado a lado com screenshots da tela em 1280 px, mais 768 e 390 px. Comparação por região, a olho, sem medir cada espaçamento em ±2 px: o relatório aponta diferenças de estrutura, texto e cor.
- Regra aplicada: o Figma é o protótipo; os padrões do sistema prevalecem (spec, UI-01, tokens e `Base*`). Diferença causada por padrão do sistema é divergência intencional.

### Fidelidade — Visão Geral (Stock-Count 07, frame `1076:2`)
- ✅ Rótulo do módulo, título, os três botões, abas com contagem, quatro indicadores, colunas, selos e "Atrasada · +2 não realizadas" em vermelho.
- ⚠️ Intencionais: filtros numa segunda linha (`BaseFilterBar`, UI 15), responsável com avatar (spec 07 §9.5), tons dos selos e ícones pela §9.1 e §9.6, rodapé da casca do sistema.
- ❔ A coluna de ações cortada com nomes longos (observação 2).

### Fidelidade — Grupos (Stock-Count 08, frames `1080:2`, `1086:2`, `1088:2`, `1086:451`)
- ✅ Lista, filtros de categoria e situação, formulário com "Dados do grupo", lista numerada com alça, setas e lixeira, "Adicionar insumos" com o diálogo em lote e "Insumo inativo: remova para salvar".
- ⚠️ Intencionais: a segunda linha do insumo "categoria · unidade" (texto ainda "a aprovar", roteiro §1.2).

### Fidelidade — Rotinas e avulsa (Stock-Count 09, frames `1090:2`, `1093:2`, `1096:2`, `1105:2`)
- ✅ Formulário em três cartões, chips dos dias (`BaseChipGroup`, UI 17), prévia em faixa azul, "Adicionar grupo" tracejado (`BaseButton variant="dashed"`, UI 17), detalhe com cartão de configuração e histórico, avulsa com o cartão "O que contar", resumo em largura total e "Responsável e modalidade".
- ⚠️ Intencionais: horário e data com máscara; o resumo da avulsa sem as abas "Por grupo"/"Avisos" lado a lado quando vazio.
- ❔ A faixa "Ocorrência atual · Prevista para · Progresso" do frame 8 só aparece com execução aberta; não havia nenhuma aberta nessa rotina na hora da captura.

### Fidelidade — Progresso e medição (Stock-Count 10, frames `1106:2`, `1112:2`, `1107:374`)
- ✅ Ficha com responsável, modalidade, início e origem; progresso com `BaseProgress` (UI 17); cartões de grupo; medição com abas, busca, parcelas, total e selos ("Contado", "Zero informado", "Pendente"), "Salvo às…" no topo.
- ⚠️ Intencionais: sem o papel embaixo do responsável (contrato); **sem a faixa azul "Contagem cega: o saldo esperado não é mostrado..."** do frame 16, porque o caso 47 da Stock-Count 10 proíbe o texto "esperado" na tela cega.

### Fidelidade — Conferência (Stock-Count 11, frames `1123:2`, `1115:459`, `1123:504`, `1116:2`)
- ✅ Cabeçalho, ficha, aviso de vendas, aviso de movimentados com "Ver movimentações" e "Revisar itens", quatro cartões, filtros, tabela com diferença em cor e sinal, causa, alertas, gaveta dos movimentados, menu do item, diálogos.
- ⚠️ Intencionais: título "{origem} · CT-NNNN" (texto da spec; o frame usa o código num selo à parte); coluna "Insumos / Grupo" (pedido do usuário, Revisão 2).
- ❔ Lotes do semi-preparado e bloco de excluídos não foram vistos com dados (nenhum semi-preparado nem item excluído nas contagens desta verificação).

### Fidelidade — Resultado (Stock-Count 12, frames `1117:2`, `1117:546`, `1118:2`)
- ✅ Cabeçalho "Validada por...", aviso de corrigida com "Ver CT-0002", cartões em R$ (admin) e de contagem (estoquista), tabela, a dica dos três pontos e a trilha com os textos da spec.
- ⚠️ Intencionais: título "{origem} · CT-NNNN"; o aviso do estoquista acima da ficha, em tom neutro (o frame o põe abaixo, em azul).
- ❔ A trilha não tem os marcadores em linha do tempo nem o ícone no título do frame 23 (lista simples com "hora · título · autor"). Pendência de design, se o time quiser o desenho do frame.

### Fidelidade — Componentes da UI 17
- ✅ `BaseProgress` (progresso geral e por grupo, gaveta dos movimentados), `BaseChipGroup` (dias da semana) e `BaseButton variant="dashed"` ("Adicionar grupo") aparecem como no desenho.
- ❔ Os nomes acessíveis dos chips se repetem: um `group "Dias da semana"` dentro de outro com o mesmo nome (o `fieldset` com `legend` e o `ToggleGroup` com `legend`). Sugestão: tirar um dos dois.

## Responsivo pendente (V16)

Medido em 768 e 390 px, contra as anotações dos frames 13 (`1101:2`), 20 (`1109:2`) e 26 (`1118:654`). ✅ feito · ❌ falta · ❔ não verificado.

| Tela | Largura | O que a anotação pede | Situação |
|------|---------|-----------------------|----------|
| Visão Geral | 768 | Indicadores 2×2; busca numa linha e filtros abaixo; tabela esconde Grupos, Frequência e Responsável | ✅ |
| Visão Geral | 390 | Indicadores 2×2 compactos | ⚠️ um por linha (decisão registrada na Stock-Count 07: em 2×2 os rótulos cortavam) |
| Visão Geral | 390 | Cada linha vira cartão | ❌ a tabela rola de lado (356 de 541 px visíveis) |
| Visão Geral | 390 | Filtros num painel "Filtros"; botões do cabeçalho viram "+" com menu | ❌ filtros empilhados; os três botões empilhados em largura total |
| Grupos | 768 | Esconde "Rotinas vinculadas" e "Alterado em" | ✅ |
| Grupos | 390 | Linhas viram cartões; busca fixa no topo | ❌ tabela rola de lado; busca não fixa |
| Grupo (criar e editar) | 390 | Coluna única; "Salvar" e "Cancelar" fixos no rodapé; ordem só pelas setas | ✅ coluna única e botões fixos; ❌ a alça de arrastar continua visível |
| Grupo | 768/390 | Diálogo de insumos a 80% (tablet) e em tela cheia (celular) | ❔ |
| Rotina (criar e editar) | 768 | Frequência, horário e fuso em 2 colunas; dias numa linha | ⚠️ os três numa linha; dias numa linha ✅ |
| Rotina | 390 | Coluna única; chips em duas linhas; "Adicionar grupo" em largura total; ações fixas | ✅ |
| Rotina (detalhe) | 768 | Configuração 2×2; tabela sem a coluna Itens | ❔ |
| Rotina (detalhe) | 390 | Faixa e configuração empilhadas; histórico em cartões | ✅ empilhadas; ❌ histórico rola de lado |
| Avulsa | 768 | O resumo sobe para o topo; escopos em abas rolantes | ❌ o resumo fica abaixo da seleção; ✅ abas |
| Avulsa | 390 | Coluna única; resumo fixo no rodapé com "Iniciar contagem" | ✅ barra fixa com o total e os botões; ⚠️ as abas de escopo rolam e escondem "Grupos" e "Itens" |
| Progresso | 768 | Grupos em 2 colunas; aviso de outra contagem em largura total | ❔ (contagens com um grupo só) |
| Progresso | 390 | Coluna única; "Enviar contagem" fixo no rodapé; **total vira barra no topo** | ✅ botão fixo; ❌ sem a barra de total |
| Medição | 768 | Ficha só com responsável e progresso (recolhida); medições numa faixa abaixo do nome | ❌ ficha completa; ⚠️ medições ao lado do nome |
| Medição | 390 | Ficha recolhida que abre ao toque; cartão por item; parcelas empilhadas; indicador de salvamento fixo no topo | ✅ cartões e parcelas; ❌ ficha aberta e indicador não fixo; ❔ teclado numérico |
| Conferência | 768 | Resumo 2×2; tabela sem Esperado e Valor est.; **detalhe do item numa gaveta** | ✅ 2×2 e colunas; ❌ sem a gaveta do item |
| Conferência | 390 | **Cada item vira cartão**; "Validar contagem" fixo; filtros num painel | ✅ botão fixo; ❌ tabela rola de lado (356 de 716 px); ❌ filtros empilhados |
| Resultado (admin) | 768 | Histórico abaixo da tabela em largura total | ✅ |
| Resultado (admin) | 390 | Histórico recolhido; a ação vira botão no cartão do item | ❌ histórico aberto; tabela rola de lado (356 de 643 px) |
| Resultado (estoquista) | 768 | Tabela sem a coluna Esperado | ❔ |
| Resultado (estoquista) | 390 | Cartões por item, sem barra de ações | ❌ tabela rola de lado (356 de 502 px) |
| Diálogos | 768/390 | 512 px centralizado; tela cheia com botões fixos no celular | ❔ |

### Responsivo fechado em 2026-11-26

_Acrescentado pela sessão do responsivo ([Stock-Count 13](../../../specs/stock-count/completed/SPEC-13-FRONT-RESPONSIVE-STOCK-COUNT.md)), sem reescrever o resto do relatório._

**Como:** backend e Vite locais (Postgres 16 do sistema, `ristoapp_dev`, destino conferido antes do `alembic upgrade head`; nada no Neon), dados fictícios da "Cantina Teste Responsivo" (seeds do projeto e um script no scratchpad: 4 grupos, 3 rotinas, uma com responsável de nome longo, CT-0001 e CT-0002 em andamento, CT-0003 enviada com item movimentado, excluído e semi-preparado, CT-0004 concluída pelo estoquista, CT-0005 da rotina diária). Chromium e Playwright pré-instalados, um contexto por largura com login pela API; em cada tela e largura: `scrollWidth` da página e da área de cada tabela, `axe-core` 4 (regra `region` desligada) em 1280, 768 e 390 px, console e respostas `4xx/5xx` da API, screenshots. Fuso `America/Sao_Paulo`. Commits `ea7b7db` a `249a376`.

**Resultado geral:** as 11 telas sem rolagem horizontal da página nas três larguras (`scrollWidth` = largura), `axe` sem violações em todas (33 de 33), console sem erros. 18 linhas da tabela passaram a ✅; 2 ❔ viraram ⚠️ (padrão do `BaseDialog`); 1 ⚠️ continua (decisão da Stock-Count 07). Dois cortes da coluna de ações em 1280 px corrigidos.

| Tela | Largura | O que a anotação pede | Situação | Evidência |
|------|---------|-----------------------|----------|-----------|
| Visão Geral | 768 | Indicadores 2×2; busca numa linha e filtros abaixo; tabela sem Grupos, Frequência e Responsável | ✅ | Sem mudança; tabela 718/718 |
| Visão Geral | 390 | Indicadores 2×2 compactos | ⚠️ | Um por linha (decisão da Stock-Count 07; fora do escopo) |
| Visão Geral | 390 | Cada linha vira cartão | ✅ | 3 cartões de rotina (nome, insumos, selo, ocorrência, menu do admin) e 4 de execução; nenhuma `<table>`; página 390/390 |
| Visão Geral | 390 | Filtros num painel "Filtros"; botões viram "+" com menu | ✅ | Busca + "Filtros" (com a contagem de ativos); painel 390×844 com os 4 filtros e "Ver resultados"; "+" "Ações da contagem" com "Gerenciar grupos", "Nova contagem" e "Nova rotina" (estoquista: só "Nova contagem", teste); foco visível no botão |
| Grupos | 768 | Esconde "Rotinas vinculadas" e "Alterado em" | ✅ | Sem mudança; 718/718 |
| Grupos | 390 | Cartões; busca fixa no topo | ✅ | 4 cartões (nome, descrição, insumos, selo, menu); depois de rolar 400 px, a barra de busca fica em `top` 64 px (abaixo da barra superior) |
| Grupo (criar e editar) | 390 | Coluna única; botões fixos; ordem só pelas setas | ✅ | `draggable="false"` nas 6 linhas e nenhuma alça; em 768 px, `draggable="true"` |
| Grupo | 768/390 | Diálogo de insumos a 80% / tela cheia | ⚠️ | 640 px no tablet (83%); 358×503 no celular, sem tela cheia: largura do `BaseDialog`, padrão do sistema (Stock-Count 13 §2) |
| Rotina (criar e editar) | 768 | Frequência, horário e fuso em 2 colunas | ✅ | Grade `327px 327px` (frequência e horário; fuso abaixo); 3 colunas em 1280 |
| Rotina | 390 | Coluna única; chips em duas linhas; ações fixas | ✅ | Sem mudança |
| Rotina (detalhe) | 768 | Configuração 2×2; tabela sem Itens | ✅ | Configuração `359px 359px`; sem Itens; o histórico passava 12 px (730/718) e foi corrigido (nome do responsável em até duas linhas): 718/718 |
| Rotina (detalhe) | 390 | Histórico em cartões | ✅ | Cartão da CT-0005 com código, data e etapa, selo, responsável, itens, acurácia (admin) e o botão de abrir |
| Avulsa | 768 | Resumo no topo; escopos em abas rolantes | ✅ | Resumo antes de "O que contar"; abas na largura natural (678/678), nenhum rótulo cortado (antes "Todos os insum…") |
| Avulsa | 390 | Coluna única; resumo fixo no rodapé | ✅ | Barra fixa com o total; as quatro abas em 2×2, todas visíveis e sem corte |
| Progresso | 768 | Grupos em 2 colunas; aviso de outra contagem em largura total | ✅ | Grade `352px 352px`; o aviso das CT-0001, 0003 e 0005 em largura total |
| Progresso | 390 | "Enviar contagem" fixo; total numa barra no topo | ✅ | Barra "4 de 9 insumos contados" com a barra de progresso; depois de rolar 600 px, `top` 64 px; um só `progressbar` da contagem |
| Medição | 768 | Ficha recolhida; medições numa faixa abaixo do nome | ✅ | Ficha com Responsável e Progresso do grupo + "Mostrar detalhes" (abre modalidade, contagem e instruções); medição a 58 px abaixo do nome, na mesma coluna; total e selo à direita |
| Medição | 390 | Ficha recolhida; cartões; parcelas empilhadas; indicador fixo; teclado numérico | ✅ | Ficha recolhida; faixa "Salvo às…" + "As medições são salvas automaticamente." em `top` 64 px depois de rolar; `inputmode="decimal"` nos campos (o teclado virtual em si não se vê no Chromium sem tela de toque) |
| Conferência | 768 | Resumo 2×2; sem Esperado e Valor est.; detalhe numa gaveta | ✅ | O nome abre a gaveta (460 px): esperado, físico, diferença, valor, causa e "Pedir recontagem"/"Excluir item"; Esc devolve o foco ao nome; "Pedir recontagem" abre só o diálogo dela. Sem a coluna Ações (ficou na gaveta): a tabela passava 67 px (785/718), agora 718/718 |
| Conferência | 390 | Cartões; "Validar contagem" fixo; filtros num painel | ✅ | 5 cartões com a diferença em destaque, esperado, físico, valor, causa e menu; botão `position: fixed`; "Filtros" |
| Resultado (admin) | 768 | Histórico abaixo da tabela | ✅ | Sem mudança; 718/718 |
| Resultado (admin) | 390 | Histórico recolhido; ação como botão no cartão | ✅ | 4 cartões, 3 com o botão "Ajustar estoque" (texto); nota do rodapé ajustada; histórico com `display: none` e "Mostrar histórico" (o `EventTimeline` já recolhia; o ❌ anterior não se reproduziu) |
| Resultado (estoquista) | 768 | Sem a coluna Esperado | ✅ | Cabeçalhos: Insumos / Grupo, Físico, Diferença, Alertas, Ações |
| Resultado (estoquista) | 390 | Cartões, sem barra de ações | ✅ | 4 cartões sem "R$" nem "Valor est." (o único "R$" da tela é o aviso da Stock-Count 12); nenhuma barra fixa |
| Diálogos | 768/390 | 512 px centralizado; tela cheia no celular | ⚠️ | "Cancelar contagem": 512 px com `left` 128 no tablet ✅; 358 px no celular, sem tela cheia (padrão do `BaseDialog`, §2 da spec) |
| Rotinas (Visão Geral) | 1280 | A coluna de ações não corta (observação 2) | ✅ | Com "Maria Aparecida Fernandes de Oliveira Teste": 1043/958 → 958/958 (nome em até duas linhas, horário que quebra, mínimos menores) |
| Conferência | 1280 | (achado desta sessão) coluna de ações com item movimentado | ✅ | 984/958 → 958/958 (coluna do nome com `min-w-28`) |

**Observação nova (sem correção):** em 1024 px (desktop estreito) as abas de escopo da avulsa em largura total ainda cortam "Todos os insumos" (o `title` mostra o texto inteiro). Fora das larguras desta verificação; vale decidir se as abas usam a largura natural abaixo de 1280 px.

## Não verificado

- `alembic downgrade -1` (não era preciso nesta verificação; segue a pendência do backend).
- Lotes do semi-preparado na conferência e bloco de excluídos com dados (nenhum semi-preparado nem item excluído nas contagens criadas).
- Contagem **aberta** na tela de medição do estoquista com "Saldo esperado" (a aberta foi criada, CT-0003 e CT-0007, mas medida só pela API e pelo admin).
- Os itens ❔ da tabela do responsivo.
- O fluxo real de Sales: o aviso de vendas foi exercitado com linhas manuais em `sale_postings` no banco local.

## Encerramento

- Postgres do sistema, backend e Vite foram ligados por esta sessão e ficam no ar até o container ser reciclado; nada de outra sessão foi parado. Contas e dados de teste ficam no `ristoapp_dev`.

## Correções de 2026-11-26 (Stock-Count 14)

_Acrescentado pela sessão das correções, sem reescrever o resto. Spec: [Stock-Count 14](../../../specs/stock-count/completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md)._

**Ambiente:** container novo (os dados da verificação anterior não existiam mais). Postgres 16 do sistema (`ristoapp_dev`, só local; destino conferido antes do `alembic upgrade head`), backend `fastapi dev` em `127.0.0.1:8000`, Vite em `127.0.0.1:5173` com `VITE_API_BASE_URL`; Chromium + Playwright por script no scratchpad, login pela API em cada contexto, 1280 px, fuso `America/Sao_Paulo`. Contas e dados fictícios recriados pela API (empresa "Cantina Teste Contagem", admin e dois estoquistas). **Atalho de dados só no banco local:** o insumo "Molho Teste" virou `semi_prepared` por `UPDATE` e recebeu dois lotes por `INSERT` (`OP-TESTE-001` com saldo zero e `OP-TESTE-002` com 3 kg), porque um semi-preparado com lotes exige ficha técnica e produção. Contagens: CT-0001 em andamento (Bruna → Davi), CT-0002 concluída (4 itens, 2 divergentes, 50%) e CT-0003 enviada, as duas com a troca de responsável.

| # | Item | Esperado | Resultado | Evidência |
|---|------|----------|-----------|-----------|
| C1 | 1 · troca de responsável | Aparece no histórico, com de quem para quem, hora e quem trocou | ✅ | Progresso (CT-0001), conferência (CT-0003) e resultado (CT-0002): "22:37 · Responsável alterado · Admin Teste Contagem — De Bruna Teste Estoque para Davi Teste Estoque."; "Contagem iniciada … Responsável: Bruna Teste Estoque." (contagens novas) |
| C2 | 2 · lotes esgotados | Fora da tabela final | ✅ | Faixa "Lotes de Molho Teste (1)" só com `OP-TESTE-002` na conferência e no resultado; pela API, `GET .../lots` → `[OP-TESTE-002, valid]` com `OP-TESTE-001` (saldo 0) no banco |
| C3 | 3 · ajuste sem mudar de rota | O painel abre na tela, preenchido; o saldo só muda ao confirmar; a tela fica | ✅ | "Nova Movimentação" por cima do resultado em Ajuste, "Leite Teste", Retirar, 2 L, motivo "Contagem CT-0002"; a URL não mudou ao abrir nem ao confirmar; `stock_movements` 5 → 5 ao abrir, 5 → 6 ao confirmar o Leite e 6 → 7 ao confirmar a Manteiga, na sequência, sem sair da tela; "Ajuste de Leite Teste registrado." e "Ajuste de Manteiga Teste registrado."; a tabela da contagem não mudou. `?novo=ajuste…` em Movimentações continua abrindo o painel preenchido |
| C4 | 4 · acuracidade com cor | Cor por faixa, número mantido | ✅ | Resultado: "50%" com `data-band="critical"` e cor `rgb(153, 27, 27)` (`danger-text`, 8,3:1); conferência com a faixa; texto oculto ", acuracidade crítica" |
| C5 | 5 · "Contagens" e ordem das abas | Nenhum "execução"; Contagens antes de Rotinas | ✅ | Abas `[Contagens 3 (ativa), Rotinas 0]` em `/contagem`; coluna "Contagem / Origem"; nenhum "execuç" no texto da Visão Geral |
| C6 | 6 · botões de adicionar | Um único primário por tela | ✅ | Formulário do grupo: "Adicionar insumos" secundário; o único primário é "Salvar grupo" |
| C7 | 7 · modalidade em cartões | Cartões como os da ficha técnica, travados quando devem | ✅ (⚠️ teclado) | Rotina: dois `radio` ("Contagem cega", "Contagem aberta") com ícone e descrição, cega marcada; avulsa do estoquista: os dois com `aria-disabled` e cega marcada. **⚠️** A seta do teclado não troca o cartão escolhido no navegador, **igual no tipo da ficha técnica** (mesmo `BaseOptionCardGroup`): achado do componente compartilhado, fora desta correção |
| C8 | 8 · barra de filtros da Medição (B2) | Abas e busca juntas no topo do cartão; busca no resto da linha | ✅ | CT-0001, Davi (estoquista): abas `[Todos (2), Pendentes (2), Contados (0)]` neutras e a busca dentro do mesmo cartão dos itens. 1280 px: busca de 700 a 1231 px (fim da barra), 12 px depois das abas; 768 px: de 436 a 727 (fim), 12 px depois das abas; 390 px: busca embaixo das abas, 324 px = largura interna da barra, abas rolando de lado na própria faixa; nenhuma rolagem lateral da página nas três larguras; barra de salvamento fixa no celular e ficha recolhível continuam. "Pendentes" e a busca "Queijo" filtram (`?busca=Queijo`) |
| — | Console | Sem erros | ✅ | Nenhum erro no console nas telas visitadas (admin e estoquista) |

**Divergências com o Figma (intencionais, design superado pela correção de 2026-11-26):** barra de filtros da Medição pela B2 (frame `1280:1190`), sem o "Recolher grupos" nem as linhas de grupo dela (decisão do usuário); aba "Execuções" e Rotinas primeiro (frame "2 · Visão Geral"), modalidade em controle segmentado (rotina, avulsa), "Adicionar insumos" primário (grupo) e "Ajustar estoque" levando a Movimentações (resultado).

**Não verificado nesta rodada:** larguras de tablet e celular das outras telas tocadas (os testes cobrem os cartões do celular; o responsivo foi fechado pela Stock-Count 13). A Medição foi conferida nas três larguras (C8).
