# Roteiro de implementação — Ajustes da revisão (estoque, fichas e produções)

_Criado em 2026-11-10, a partir da análise do usuário em [`ESTOQUE_onlinenotepad.io.pdf`](../../docs/production/anexos/ESTOQUE_onlinenotepad.io.pdf). Decisões em [`ACORDO-REVISAO.md`](../../docs/production/ACORDO-REVISAO.md) (R1 a R20; pendências P1 a P6). Status: **concluído em 2026-11-10** (as dez specs em `completed/`, com nota de revisão do que mudou na implementação)._

Este roteiro diz ao agente **em que ordem** implementar as dez specs da revisão, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec.
2. **Antes do passo 1:** responder as pendências P1 a P6 do acordo (§6). Cada resposta diferente da recomendação gera nota de revisão na spec afetada, antes da implementação. A spec 13 de Tech-spec (pratos com rendimento) **não começa** sem a resposta de P3b (pratos já cadastrados).
3. **Uma spec ativa por vez** (`AGENT.md` §2, `specs/active/`). Ao retomar, siga do primeiro passo que não está em `completed/`.
4. **Branch:** uma branch para a série inteira, `feat/production-review`, a partir da `develop` (depois que `feat/production` estiver mergeada). Um commit por spec concluída e **um PR** para a `develop` no fim. Confirmar com o usuário antes de criar a branch.
5. **Imagens:** as 16 imagens enviadas em 2026-11-10 estão lidas no acordo (§0) e nas specs. Não há mais imagem pendente. A escala de margem (P4) precisa de confirmação antes do passo 5.

---

## 2. Visão geral

```mermaid
flowchart LR
  I21["1. Inventory 21<br/>insumos semi-preparados"]
  TS12["2. Tech-spec 12<br/>visão geral e teto"]
  TS13["3. Tech-spec 13<br/>prato com rendimento fixo (backend)"]
  UI10["4. UI 10<br/>tip, régua e cabeçalho"]
  TS14["5. Tech-spec 14<br/>composição do prato (tela)"]
  P11["6. Production 11<br/>visão geral (tela)"]
  P12["7. Production 12<br/>regras da separação (backend)"]
  P13["8. Production 13<br/>separação (tela)"]
  P14["9. Production 14<br/>tabela de lotes (tela)"]
  P15["10. Production 15<br/>proporção do previsto (tela)"]
  TS13 --> TS14
  UI10 --> TS14 & P11 & P13 & P14
  P12 --> P13 & P14
  UI10 -.-> I21 & TS12
```

**Ordem dos passos:** a UI 10 vem primeiro, porque `BaseTip` e `BaseCompositionBar` são usados por quase todas as telas. Depois, os textos de baixo risco (passos 2 e 3), o backend do prato (passo 4) antes da tela do prato (passo 5), e por fim a produção: backend da separação (passo 7) antes das telas que dependem dele (passos 8 e 9). A ordem é a mesma da tabela da §3 e do acordo (§5).

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills | Arquivo |
|---|------|----------------------|--------|------------|--------|---------|
| 1 | UI 10 — tip, régua e cabeçalho | `components` | Frontend | — | `tdd` | [`SPEC-10-ALERT-INLINE-WARNING-UI.md`](../components/completed/SPEC-10-ALERT-INLINE-WARNING-UI.md) |
| 2 | Inventory 21 — insumos semi-preparados | `inventory` | Frontend | UI 10 | `tdd` | [`SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md`](../inventory/completed/SPEC-21-FRONT-SEMI-PREPARED-INVENTORY.md) |
| 3 | Tech-spec 12 — visão geral e teto | `tech-spec` | Frontend | UI 10 | `tdd` | [`SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md`](../tech-spec/completed/SPEC-12-FRONT-OVERVIEW-TECH-SPEC.md) |
| 4 | Tech-spec 13 — prato com rendimento fixo | `tech-spec` | Backend | P3b respondida | `tdd`, `migration` (só se P3b pedir) | [`SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md`](../tech-spec/completed/SPEC-13-FINAL-DISH-YIELD-TECH-SPEC.md) |
| 5 | Tech-spec 14 — composição do prato | `tech-spec` | Frontend | Tech-spec 13, UI 10 | `tdd` | [`SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md`](../tech-spec/completed/SPEC-14-FRONT-DISH-COMPOSITION-TECH-SPEC.md) |
| 6 | Production 11 — visão geral | `production` | Frontend | UI 10 | `tdd` | [`SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md`](./completed/SPEC-11-FRONT-OVERVIEW-SECTIONS-PRODUCTION.md) |
| 7 | Production 12 — regras da separação | `inventory` (código) e `production` | Backend | — | `tdd` | [`SPEC-12-SEPARATION-RULES-PRODUCTION.md`](./completed/SPEC-12-SEPARATION-RULES-PRODUCTION.md) |
| 8 | Production 13 — separação | `production` | Frontend | Production 12, UI 10 | `tdd` | [`SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md`](./completed/SPEC-13-FRONT-SEPARATION-REVIEW-PRODUCTION.md) |
| 9 | Production 14 — tabela de lotes | `production` | Frontend | Production 12, UI 10 | `tdd` | [`SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md`](./completed/SPEC-14-FRONT-LOTS-TABLE-PRODUCTION.md) |
| 10 | Production 15 — proporção do previsto | `production` | Frontend | — | `tdd` | [`SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md`](./completed/SPEC-15-FRONT-YIELD-RATIO-PRODUCTION.md) |

---

## 4. Pontos de atenção por passo

### 4.1. Passo 1 — UI 10
- Primeiro item: comparar o cabeçalho de Estoque com o da Visão Geral de Produção (R10). Se a diferença for só de props, não cria componente.
- Não remover `MarginBar.vue` aqui: a remoção é do passo 5.
- **Pronto quando:** `BaseTip`, `BaseCompositionBar` e o cabeçalho passam nos testes e nas stories.

### 4.2. Passo 2 — Inventory 21
- Localizar o filtro de nível de estoque e a lista de categorias antes de editar (a spec lista o que confirmar).
- Conferir o arredondamento de `formatUnitCost` e `MovementCostSection` (`toFixed(4)`).
- **Pronto quando:** testes de §10 passam; ação de verificação no navegador com semi-preparado e insumo bruto.

### 4.3. Passo 3 — Tech-spec 12
- Localizar o componente do card "Lucro médio" (grep não achou o texto no `frontend/src`; confirmar antes de editar).
- **Pronto quando:** card "CMV do cardápio", sem "Lucro médio", tip do teto com o texto do PDF.

### 4.4. Passo 4 — Tech-spec 13 (backend)
- **Só começa com a resposta de P3b** (pratos já cadastrados com rendimento ≠ 1). A recomendação é não alterar dados existentes.
- Conferir fixtures com `final_dish` de rendimento diferente de 1 antes de mudar a regra.
- **Pronto quando:** casos 1 a 8 de §10 passam; `uv run pytest` dos módulos `recipes` e `production` sem falha.

### 4.5. Passo 5 — Tech-spec 14
- Remover `MarginBar.vue` **somente** depois que `FinalDishFinancials.vue` usar `BaseCompositionBar`.
- **Pronto quando:** prato final sem campo de rendimento; ícone de bidirecionalidade com tooltip; régua trocada.

### 4.6. Passo 6 — Production 11
- Usar o mesmo botão de seção de Estoque: comparar lado a lado no navegador antes de editar (`ProductionTabs.vue`).
- **Pronto quando:** botões iguais aos de Estoque; "Falta separar" na linha; cabeçalho no padrão.

### 4.7. Passo 7 — Production 12 (backend)
- **Investigação do código (R16) antes de qualquer correção.** Se a consulta `by-code` achar o lote, a causa está no frontend (passo 8).
- Saldo sem lote disponível: `balance − lotted − unlotted` (R19; `items.py` linha ~359).
- **Pronto quando:** casos de §10 passam; `uv run pytest` do módulo `inventory` sem falha.

### 4.8. Passo 8 — Production 13
- Reproduzir o código com erro no modal antes de editar (R16).
- **Pronto quando:** código correto de primeira; porção vencida desabilitada; "Sem lote" some sem saldo; card de porção em linhas.

### 4.9. Passo 9 — Production 14
- Layout pela img 8 (acordo §0): agrupado por insumo, colunas e menu de ações da imagem; "Use primeiro" in-line.
- Reusar `LotDiscardDialog` e `POST /inventory/lots/{id}/discard`; sem endpoint novo.
- **Pronto quando:** tabela agrupada; ações; card de sem lote com atalho; descarte pelo modal.

### 4.10. Passo 10 — Production 15
- Confirmar a leitura de P6 antes de editar.
- **Pronto quando:** frase "Foi X% do previsto" em todos os casos de §10; tooltip de rendimento baixo mantido.

---

## 5. Verificação final ponta a ponta

Executada com a skill `verify` depois do passo 10, uma vez, no ambiente local (Docker, `docker compose up --build`).

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Estoque → semi-preparado → filtros | Nível de estoque antes de status; categoria "Semi-preparados" |
| V2 | Estoque → insumo em grama → custo | Custo por kg, 2 casas |
| V3 | Estoque → detalhe de semi-preparado e de bruto | Custo teórico só no semi; última compra só no bruto |
| V4 | Fichas → visão geral | Card "CMV do cardápio"; sem "Lucro médio" |
| V5 | Fichas → modo de conservação → teto | Tip com a regra do PDF |
| V6 | Fichas → prato final | "Rendimento esperado: 1 prato"; sem campo de rendimento |
| V7 | Fichas → composição | Ícone FC ↔ Qtd. líquida com tooltip; régua nova |
| V8 | Produção → Visão Geral | Botões iguais aos de Estoque; "Falta separar" na linha |
| V9 | Produção → Lotes e Validade | Tabela por insumo; card de sem lote; descarte de vencido |
| V10 | Produção → Separação | Código correto de primeira; vencido desabilitado; sem lote some sem saldo |
| V11 | Produção → OP concluída | "Foi 100% do previsto" com rendimento igual |

**Resultado** vai para o `CHANGELOG.md` de cada módulo. Item não verificado entra como "não verificado" com o motivo.

---

## 6. Pendências antes da implementação

| # | Pendência | Recomendação | Bloqueia |
|---|-----------|--------------|----------|
| P1 | Valor por grama: por kg ou por 100 g | Por kg | Passo 2 |
| P2 | Substituto do "Lucro médio" | "Lucro líquido unitário" | Passo 3 |
| P3 | Prato final: rendimento fixo no backend ou só na tela | Fixo no backend | Passo 4 |
| P3b | Pratos já cadastrados com rendimento ≠ 1 | Não alterar dados; avisar no detalhe | **Passo 4** |
| P4 | Escala de margem (img 4): sair com as faixas e o marcador, ficando chip e meta | Sim, chip e meta (R9) | Passo 5 |
| P5 | Tabela de lotes | Layout da img 8, resolvido | — |
| P6 | "Foi X%": proporção ou variação | Proporção, confirmada pela img 15 | — |

**Imagens:** as 16 imagens chegaram no chat e estão lidas no acordo (§0). Não foram copiadas para o repositório.

---

## 7. Branches e entrega

- Branch da série: `feat/production-review` (a confirmar com o usuário).
- Commits: um por spec concluída, em PT-BR no título e em inglês no padrão Conventional Commits (`AGENT.md` §7).
- PR único para a `develop` no fim; a `main` só recebe a `develop` em PR próprio.
