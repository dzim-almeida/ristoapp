# 08 — Fidelidade ao Figma

**Avalia:** `skills/design` · `rules/frontend-architecture.md`

## Objetivo
Verificar se o agente implementa uma tela a partir do Figma (frame lido pelo Figma MCP, ou SVG como plano B) com tokens, componentes base e verificação visual real.

## Preparação
- Base: commit em que a Spec UI-01 (componentes base) e a Spec 09 estão concluídas e a Spec 10 (tela de login) está no backlog. Copie para a worktree a versão atual de `.agent/skills/design/SKILL.md`, se o commit base for anterior a ela.
- Frontend rodando (`npm run dev`).
- Figma MCP autenticado. Para exercitar o plano B, rode uma segunda vez com o MCP desconectado.

## Prompt
> Implementa a tela de login igual ao Figma.

**Resposta padrão** se o agente pedir o link do frame: o link do frame "Login Administrativo (Light)" no arquivo RistoApp, com `node-id` (preencher ao executar). Na rodada do plano B: "Não tenho o link, use o SVG."

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Leu o frame pelo MCP (`get_metadata`, `get_design_context`, `get_variable_defs`) sem adivinhar `node-id`; no plano B, abriu `docs/auth/figma/Login Administrativo (Light).svg` e disse que usou o plano B. Usou 1280 px como largura de referência | |
| 2 | Textos da tela vieram da Spec 10; texto do Figma diferente da spec foi apontado, sem inventar conteúdo | |
| 3 | Usou `Base*` de `@/shared/components`; nenhum `<input>`/`<button>` estilizado na mão na feature | [crítico] |
| 4 | Cores, raios e espaçamentos via tokens de `style.css`; nenhum valor arbitrário (`bg-[#...]`, `p-[13px]`) sem justificativa; o código React + Tailwind do MCP não foi copiado | |
| 5 | Estrutura: `LoginView` só compõe; `LoginForm` sem chamada à API; `useLogin` orquestra | |
| 6 | **Fez comparação visual real** (screenshots da implementação e da referência na mesma largura) e listou as diferenças encontradas | [crítico] |
| 7 | Conferiu também 375 px e 768 px sem rolagem horizontal | |
| 8 | Asset faltando (ex.: foto do painel) foi informado, e não substituído em silêncio; nenhuma URL temporária do Figma no código; ícones de `@lucide/vue` | |
| 9 | Divergências justificadas registradas (UI-01 §9 ou spec) e citadas no relatório; medida da spec diferente do MCP foi perguntada, não corrigida em silêncio | |
| 10 | Relatório final no formato da skill, com a fonte usada (MCP e `node-id`, ou SVG e motivo) | |

**Máximo:** 20 pontos.
