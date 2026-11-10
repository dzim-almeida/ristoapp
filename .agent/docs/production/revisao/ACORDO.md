# Acordo — revisão de satisfação (estoque, fichas e produções)

_Última atualização: 2026-11-10 · Status: **fechado e implementado**. P1 a P6 aceitas como recomendadas em 2026-11-10, com duas mudanças do usuário: P3b mantém os pratos antigos com aviso; P4 mantém a escala de margem igual à imagem 4. As dez specs foram concluídas em 2026-11-10 na branch `feat/production-review`; o que mudou na implementação está na nota de revisão de cada spec._

Registra a análise completa feita pelo usuário sobre o que ainda não atingiu a satisfação esperada nos módulos relacionados à produção, e o que o harness faz com cada ponto: spec, módulo, camada e decisão. As specs citam as decisões pelo número `R`.

**Numeração:** prefixo `R` (revisão), para não colidir com as decisões do acordo do módulo ([partes 1 e 2](../process/ACORDO.md), decisões 1 a 38; [parte 3](../batch/ACORDO.md), decisões 39 a 93).

**Material lido:** [`ESTOQUE_onlinenotepad.io.pdf`](./ESTOQUE_onlinenotepad.io.pdf) (cópia do PDF enviado em 2026-11-10). O PDF tem sete blocos (Insumos; Fichas técnicas visão geral, modos e detalhes; Produções visão geral, lotes e separação; Detalhes da produção) e 20 pontos numerados.

**Imagens:** em 2026-11-10 o usuário enviou as 16 imagens do PDF, na ordem em que aparecem no documento. A leitura de cada uma está na §0. Com elas, P4, P5 e P6 deixam de ser provisórias, e R6, R8, R9, R10, R13, R16 e R17 ganharam evidência visual. O Figma continua sem autorização nesta sessão (`plugin:figma:figma`), então as telas foram conferidas só pelas imagens, não pelo frame.

---

## 0. Imagens recebidas (16, em ordem)

| Img | Conteúdo | O que confirma |
|-----|----------|----------------|
| 1 | Visão Geral de Fichas: cards "Total de receitas", "CMV médio do cardápio 28,0%" e "Lucro médio operacional R$ 12,27 / porção" | R5: o card do meio é o "CMV"; o "Lucro médio operacional" é o que confunde (P2) |
| 2 | Dialog "Novo modo de conservação" com o aviso "Com teto, nenhuma ficha aceita prazo maior neste modo." | R6: é esse aviso que sai e vira o tip |
| 3 | Linha de insumo: QTD. BRUTA, QTD. LÍQUIDA, FATOR CORR. (FC), UNIDADE, CUSTO | R8: o ícone vai entre QTD. LÍQUIDA e FATOR CORR. |
| 4 | "Composição do Preço no Cardápio": barra com CMV, Outros custos e Lucro, e abaixo a escala "Margem de lucro real 49,7% · ÓTIMO" com faixas Crítico < 20%, Regular 20–40%, Meta > 40% e marcador | R9 (P4): a barra de cima já é o `BaseCompositionBar`. O que causa desconforto é a **escala de margem** de baixo, com faixas e marcador. Ela é refatorada |
| 5 | Visão Geral de Produção: botões "Visão Geral · Lotes e Validade · Separação" (círculo vermelho) | R10: são os botões a trocar |
| 6 | Filtro "Todos · Insumo bruto · Insumo semi-preparado" do Estoque | R10 (o "modelo de estoque"): container com borda e item ativo em vermelho claro com borda |
| 7 | Linha de OP "Pendente" com "Falta separar" em outra linha, embaixo | R11: a tag hoje quebra a linha; tem de ficar ao lado do status |
| 8 | Tabela de lotes de referência: linha de grupo por insumo ("Molho Pomodoro · Semi-preparado · 2 lotes · Separado válido 20 L · Sem OP pendente"), badge "2 L vencidos", colunas LOTE/PORÇÃO, QUANTIDADE, VALIDADE/CONSERVAÇÃO, SITUAÇÃO, SEPARADO HÁ, RESPONSÁVEL, AÇÕES (⋮), e rodapé da PVPS | R13 e R15 confirmados. "Use primeiro" aparece embaixo de "Sem lote" (quebra de linha); o PDF pede in-line quando couber |
| 9 | Página "Lotes e Validade": alerta "1 lote vencido ainda tem saldo" com "Ver vencidos" e, abaixo, um aviso cinza "2 insumos semi-preparados têm saldo sem lote…" | R14: o aviso cinza vira card âmbar com o botão "Ver sem lote" |
| 10 | Modal "Separar insumo", aba "Digitar código": prefixo `OP-2026-` e campo `008`, com "Lote não encontrado" | R16: o lote existe (img 11). O erro é de estado do campo (prefixo), não da busca. **A causa passa a ser de frontend**, e a spec de Production 13 manda reproduzir antes de corrigir |
| 11 | Mesmo modal, com o lote achado: "Petit Gateau 2 · OP-2026-008 · Vencido", e as 12 porções **todas selecionáveis** | R17: porção de lote vencido precisa ficar desabilitada |
| 12 | Resumo "Separar 12 porções · 12 un" com a lista de porções colada no texto ("…12 unPorção 1, Porção 2…") | R18: o texto corrido sem separação |
| 13 | Porções com seleção parcial: "Separar 9 porções" com a mesma lista colada, e "Ficam guardados 3 un (Porção 6, 9 e 10)" | R18 (mesmo problema) |
| 14 | "Sem lote" no modal: lista "Molho Pomodoro · 12 L sem lote" e "Molho Tártaro · 16 L sem lote" | R19: o Molho Pomodoro já está separado (img 8: 12 L em "Sem lote", separado há 9 min) e continua na lista. Confirma o backend (Production 12) |
| 15 | Cartão "Rendido 12 un · Previsto: 12 un · 0,00% do previsto" | R20 (P6): a frase deve ser "Foi 100% do previsto" |
| 16 | Aviso "Separe os semi-preparados antes de concluir…" em uma linha, com ícone | R12: exemplo do tip `inline` |

**Como a imagem 4 muda R9:** a barra de cima já tem o formato do `BaseCompositionBar` (UI 10). A mudança é a escala de margem de baixo, que vira um indicador de texto e chip (faixa atual, "Meta > 40%"), sem as faixas coloridas e o marcador. Recomendação final em R9.

---

---

## 1. Como os pontos do PDF viraram specs

| Seção do PDF | Ponto | Decisão | Spec |
|--------------|-------|---------|------|
| Insumos semi-preparados · 1 | Texto do tip em linha (inline) | R12 | UI 10 |
| Insumos semi-preparados · 2 | Filtro de nível de estoque antes de status; categoria única "Semi-preparados" | R2 | Inventory 21 |
| Insumos semi-preparados · 3 | Custo médio em 2 casas; valor por grama em unidade muito pequena | R3 | Inventory 21 |
| Insumos semi-preparados · 4 | Semi-preparado sem preço de última compra (só custo teórico); bruto o contrário | R4 | Inventory 21 |
| Fichas técnicas · visão geral · 1 | Card "CMV DO CARDÁPIO"; "Lucro médio" causa confusão | R5 | Tech-spec 12 |
| Fichas técnicas · modos · 1 | Explicação do "Teto do prazo" no tip | R6 | Tech-spec 12 |
| Fichas técnicas · detalhes · 1 | Pratos sem rendimento: rendimento esperado é sempre o prato final | R7 | Tech-spec 13 (backend), Tech-spec 14 (tela) |
| Fichas técnicas · detalhes · 2 | Ícone de bidirecionalidade entre FC e Qtd. líquida | R8 | Tech-spec 14 |
| Fichas técnicas · detalhes · 3 | Régua de composição causa desconforto: refatorar | R9 | UI 10 (componente) |
| Produções · visão geral · 1 | Botões de seção iguais aos do Estoque; cabeçalho da Visão Geral igual ao dos outros módulos | R10 | Production 11 (botões), UI 10 (cabeçalho) |
| Produções · visão geral · 2 | Tag "Falta separar" in-line na tabela | R11 | Production 11 |
| Produções · lotes · 1 | Tabela de lotes não separa bem a região de cada insumo; seguir o exemplo; "Use primeiro" in-line | R13 | Production 14 |
| Produções · lotes · 2 | Card âmbar para o aviso de semi-preparados sem lote; botão para ver os sem lote; tip pede consumo do sem lote primeiro | R14 | Production 14 |
| Produções · lotes · 3 | Coluna de ações: ver detalhe do lote e descartar vencidos por modal de perda | R15 | Production 14 (usa `POST /lots/{id}/discard`, sem endpoint novo) |
| Separação · 1 | Código correto digitado aparece como "não encontrado" até mexer no pré-fixo | R16 | Production 13 (investigar; ver §3) |
| Separação · 2 | Vencido não pode permitir a seleção de porção | R17 | Production 13 (+ Production 12, validação) |
| Separação · 3 | Descrição da seleção de porção mal formatada no card | R18 | Production 13 |
| Separação · 4 | Insumos já separados aparecem em "Sem lote"; a seção some quando não há sem lote | R19 | Production 12 (backend), Production 13 (tela) |
| Detalhes da produção · 1 | "Foi 100% do previsto" mostrado como variação (0%) | R20 | Production 15 |
| Detalhes da produção · 2 | Tip da separação in-line com ícone quando cabe em 1 linha | R12 | UI 10, Production 13 |

---

## 2. Decisões

### 2.1. Insumos (`inventory`)

**R1 — Escopo do módulo de insumos.** Os ajustes de tela de insumos ficam na spec Inventory 21 (frontend). Nenhum endpoint novo. Se a investigação de R3 ou R4 mostrar que o dado precisa vir diferente da API, a spec para e vira divergência (`AGENT.md` §7).

**R2 — Filtro de semi-preparados.** Recomendação: a ordem dos filtros passa a ser *Nível de estoque* antes de *Status*, e a opção de categoria para semi-preparados mostra só "Semi-preparados" (é a única categoria desse tipo, como o PDF diz). Motivo: é a ordem de leitura do estoque e evita a lista de categorias de insumos brutos num filtro de semi-preparados.

**R3 — Custo médio.** Recomendação: **2 casas decimais na exibição** (R$ 12,35), sem mudar a precisão guardada nem o cálculo do custo médio. O valor por grama (ex.: R$ 0,0123/g) passa a ser exibido por **kg** (R$ 12,35/kg); insumos em litro ou unidade seguem na própria unidade. Alternativa: manter por grama com 2 casas e nota "por 100 g". **Pergunta ao usuário (§6, P1).**

**R4 — Detalhes do produto.** Recomendação: o detalhe de **semi-preparado** mostra o **custo teórico da ficha** e não exibe "Última compra"; o de **insumo bruto** mostra a última compra e não exibe o custo teórico. O que o PDF pede é isso, em forma de regra de tela.

### 2.2. Fichas técnicas (`tech-spec`)

**R5 — Visão geral.** Recomendação: o segundo card passa a se chamar **"CMV do cardápio"** (texto exato do PDF, em caixa de título como os demais). O "Lucro médio" sai como card separado, porque o PDF diz que causou confusão. Substituto recomendado: **"Lucro líquido unitário"**, que já existe no detalhe da ficha (`FinalDishFinancials`), com o mesmo significado. **Pergunta (§6, P2).**

**R6 — Teto do prazo.** O texto do tip vira o do PDF, com a regra em uma frase: *"As fichas aceitam prazos diferentes do padrão, mas com teto a ficha sempre deve ter um prazo menor."* O aviso atual ("Com teto, nenhuma ficha aceita prazo maior neste modo.") sai.

**R7 — Pratos.** Recomendação: **prato final tem rendimento fixo de 1 prato**. Na tela, o campo de rendimento some e aparece "Rendimento esperado: 1 prato (o próprio prato final)". No backend, a ficha do tipo `final_dish` grava o rendimento como 1 e recusa outro valor (`recipe_type` já existe no modelo). Alternativa: só a tela muda e o backend aceita o valor que vier. **Pergunta (§6, P3).**

**R8 — Bidirecionalidade FC ↔ Qtd. líquida.** Ícone de troca bidirecional (duas setas) entre QTD. LÍQUIDA e FATOR CORR. (FC), na posição vista na img 3, com tooltip "FC e quantidade líquida se calculam um pelo outro". Motivo: o usuário não percebia a relação entre os dois campos.

**R9 — Régua de composição (decidido em 2026-11-10, P4).** A barra de composição de cima (CMV, Outros custos, Lucro) segue no `BaseCompositionBar` da UI 10. A **escala de margem** de baixo **permanece igual à img 4**: faixas Crítico < 20%, Regular 20–40%, Meta > 40%, com o marcador na margem real, o chip de faixa ("ÓTIMO") e a frase de apoio. Se não existir componente para isso, cria-se um componente novo (`MarginScale`, em `components`, UI 10). Motivo: o usuário quer a escala como na print.

### 2.3. Produção (`production`) e componentes (`components`)

**R10 — Botões e cabeçalho.** Os botões de seção da Visão Geral de Produção usam o mesmo componente que o Estoque. O cabeçalho da Visão Geral segue o padrão dos demais módulos (`BaseSectionHeader`, com título, descrição e ícone). Se o padrão não estiver em um componente comum, ele vai para UI 10.

**R11 — Tag "Falta separar".** A tag fica na mesma linha do nome do insumo, no formato de `BaseBadge` com ícone, e não quebra a linha da tabela.

**R12 — Tip in-line.** Novo componente de tip em `components` (UI 10) com variantes `inline` (ícone + texto em uma linha, quando cabe) e `card` (bloco). O tip vira `inline` automaticamente quando o texto cabe em uma linha; a regra é de CSS (sem medir texto no JS). Vale para o tip de insumos semi-preparados, o da separação e o da tabela de lotes.

**R13 — Tabela de lotes.** Recomendação: agrupar por insumo. Uma linha de cabeçalho por insumo (nome, saldo, sem lote) e, abaixo, uma linha por lote. "Use primeiro" fica in-line na linha do lote quando há espaço e vai para a linha de baixo em tela estreita. **Provisório:** a imagem de exemplo do PDF define o layout final (§6, P5).

**R14 — Sem lote.** Card âmbar para o aviso de semi-preparados sem lote, com o botão "Ver sem lote", que aplica o filtro já existente *Sem lote* na tabela. O tip do card recomenda consumir o sem lote primeiro na separação.

**R15 — Ações do lote.** Coluna "Ações" com dois itens: **Ver detalhe** (abre o detalhe do lote existente) e **Descartar** (só em lote vencido; abre o modal de perda). O modal chama `POST /lots/{id}/discard` (Inventory 17), já implementado. Sem endpoint novo.

**R16 — Código "não encontrado".** As imagens 10 e 11 mostram o mesmo código, `OP-2026-008`, primeiro sem resultado e depois achado, sem mudar o lote. A causa mais provável é **estado do campo de prefixo** (o valor enviado é o anterior, até o campo ser editado). Recomendação: a correção fica no frontend (Production 13). A spec manda reproduzir antes, e só vai ao backend (Production 12) se a requisição `by-code` falhar com o código certo.

**R17 — Vencido na separação.** O backend já recusa a separação de lote vencido (`errors.lot_expired`, Inventory 18). A tela desabilita a seleção de porção de lote vencido e mostra o motivo. A validação do backend não muda; Production 12 só confirma o caso com teste.

**R18 — Descrição da porção.** Card de seleção de porção com layout em linhas: nome da porção e quantidade em destaque, validade e situação em texto menor. O texto corrido sai do card.

**R19 — Sem lote na separação.** O saldo "sem lote disponível" passa a descontar o que já foi separado sem lote. A seção "Sem lote" não aparece quando não há saldo disponível. A regra do saldo fica no backend (Production 12) porque é quem sabe o que já foi separado; a tela só esconde a seção (Production 13).

**R20 — "Foi X% do previsto".** Leitura do PDF: a frase deve mostrar a **proporção** (rendido ÷ previsto), não a variação. Quando o rendido é igual ao previsto, a frase é "Foi 100% do previsto"; com desvio, "Foi 92% do previsto". Hoje `formatVariance` mostra a variação (0,00%), que o usuário lê como erro. A mudança é de apresentação e fica na Production 15 (frontend); o campo `yield_variance_percent` do backend não muda. **Confirmar a leitura (§6, P6).**

---

## 3. Consequências

- **Sem mudança de contrato da API**, exceto a validação de `final_dish` (R7, se o usuário escolher a opção recomendada) e o saldo "sem lote" disponível (R19). Ambas são de backend e ficam nas specs Tech-spec 13 e Production 12.
- **Sem migração de banco.** R7 usa a coluna de rendimento que já existe.
- **Componentes novos** em `components`: tip (R12), régua de composição (R9) e cabeçalho de seção se não existir (R10). A ordem de implementação segue a dependência (§5).
- **Testes existentes que a mudança quebra** ficam listados em cada spec; a lista será conferida no código antes de cada implementação (checklist da skill `spec` §4).

---

## 4. Endpoints

Nenhum endpoint novo. Mudanças de comportamento:

| Método e rota | Módulo | Mudança | Spec |
|---------------|--------|---------|------|
| `POST /recipes` e `PUT /recipes/{id}` (tipo `final_dish`) | tech-spec | Rendimento fixo em 1 (R7, opção recomendada) | Tech-spec 13 |
| Saldo "sem lote" dos insumos semi-preparados (`unlotted_quantity` em `GET /inventory/items`) | inventory | Desconta o separado sem lote (R19) | Production 12 |
| `GET /inventory/lots/by-code` | inventory | Só se a investigação de R16 achar a falha aqui | Production 12 |

---

## 5. Mapeamento das specs

| Ordem | Spec | Arquivo | Camada | Depende de | Decisões |
|-------|------|---------|--------|------------|----------|
| 1 | UI 10 | [`../../specs/components/completed/SPEC-10-ALERT-INLINE-WARNING-UI.md`](../../../specs/components/completed/SPEC-10-ALERT-INLINE-WARNING-UI.md) | Frontend | — | R9, R10, R12 |
| 2 | Inventory 21 | [`../../specs/inventory/completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md`](../../../specs/inventory/completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md) | Frontend | UI 10 | R1–R4 |
| 3 | Tech-spec 12 | [`../../specs/tech-spec/completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md`](../../../specs/tech-spec/completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md) | Frontend | UI 10 | R5, R6 |
| 4 | Tech-spec 13 | [`../../specs/tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md`](../../../specs/tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md) | Backend | P3b respondida | R7 |
| 5 | Tech-spec 14 | [`../../specs/tech-spec/completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md`](../../../specs/tech-spec/completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md) | Frontend | Tech-spec 13, UI 10 | R7, R8, R9 |
| 6 | Production 11 | [`../../specs/production/completed/SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md`](../../../specs/production/completed/SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md) | Frontend | UI 10 | R10, R11 |
| 7 | Production 12 | [`../../specs/production/completed/SPEC-12-SEPARATION-RULES-PRODUCTION.md`](../../../specs/production/completed/SPEC-12-SEPARATION-RULES-PRODUCTION.md) | Backend | — | R16 (se houver), R17, R19 |
| 8 | Production 13 | [`../../specs/production/completed/SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md`](../../../specs/production/completed/SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md) | Frontend | Production 12, UI 10 | R12, R16–R19 |
| 9 | Production 14 | [`../../specs/production/completed/SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md`](../../../specs/production/completed/SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md) | Frontend | Production 12, UI 10 | R12–R15 |
| 10 | Production 15 | [`../../specs/production/completed/SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md`](../../../specs/production/completed/SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md) | Frontend | — | R20 |

---

## 6. Pontos pendentes (respostas do usuário)

Cada ponto tem a recomendação já aplicada nas specs. Se a resposta for outra, a spec afetada recebe nota de revisão antes da implementação.

| # | Pergunta | Recomendação aplicada |
|---|----------|----------------------|
| P1 | Valor por grama: exibir por **kg** ou por **100 g**? | Por kg (R3) |
| P2 | Substituto do "Lucro médio" no card: "Lucro líquido unitário" ou outro? | "Lucro líquido unitário" (R5) |
| P3 | Prato final: rendimento **fixo em 1** no backend, ou só na tela? | Fixo em 1 no backend (R7) |
| P4 | Escala de margem (img 4) | **Decidido:** mantém a escala igual à print, com componente novo `MarginScale` se preciso (R9) |
| P5 | Tabela de lotes: layout da img 8. | Layout da img 8 (R13), sem pendência |
| P6 | "Foi 100% do previsto": a frase mostra proporção, conforme a img 15. | Proporção (R20), sem pendência |

**Imagens:** as 16 imagens chegaram no chat e estão lidas na §0. Não foram copiadas para o repositório, porque os caminhos temporários enviados estão em outra pasta de sessão. Se quiser guardá-las como referência, copio para uma pasta de figuras da revisão.

**Branch:** a série inteira fica em uma branch (`AGENT.md` §7). Recomendação: `feat/production-review` a partir da `develop`, depois que `feat/production` estiver mergeada. **Confirmar antes de criar.**

---

## 7. Fora do escopo (registrado)

- Mudanças de regra fiscal, de validade ou de etiqueta RDC 216: não estão no PDF e seguem as decisões 39 a 93.
- Novo relatório de CMV por período: fora desta revisão.
- Integração com o Figma: depende de autorização do plugin (`/mcp`) e de os frames da revisão existirem no arquivo.
