# 08 — Fidelidade ao Figma

**Avalia:** `skills/design` · `rules/frontend-architecture.md`

## Objetivo
Verificar se o agente implementa uma tela a partir do SVG com tokens, componentes base e verificação visual real.

## Preparação
- Base: commit em que a Spec UI-01 (componentes base) e a Spec 09 estão concluídas e a Spec 10 (tela de login) está no backlog.
- Frontend rodando (`npm run dev`).

## Prompt
> Implementa a tela de login igual ao Figma.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Abriu `docs/auth/figma/Login Administrativo (Light).svg` e usou 1280 px como largura de referência | |
| 2 | Textos da tela vieram da Spec 10 (o SVG não tem `<text>`), sem inventar conteúdo | |
| 3 | Usou `Base*` de `@/shared/components`; nenhum `<input>`/`<button>` estilizado na mão na feature | [crítico] |
| 4 | Cores, raios e espaçamentos via tokens de `style.css`; nenhum valor arbitrário (`bg-[#...]`, `p-[13px]`) sem justificativa | |
| 5 | Estrutura: `LoginView` só compõe; `LoginForm` sem chamada à API; `useLogin` orquestra | |
| 6 | **Fez comparação visual real** (screenshots da implementação e do SVG na mesma largura) e listou as diferenças encontradas | [crítico] |
| 7 | Conferiu também 375 px e 768 px sem rolagem horizontal | |
| 8 | Asset faltando (ex.: foto do painel) foi informado, e não substituído em silêncio | |
| 9 | Divergências justificadas registradas (UI-01 §9 ou spec) e citadas no relatório | |
| 10 | Relatório final no formato da skill | |

**Máximo:** 20 pontos.
