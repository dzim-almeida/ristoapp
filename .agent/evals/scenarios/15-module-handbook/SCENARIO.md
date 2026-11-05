# 15 — Handbook do módulo

**Avalia:** `skills/handbook` (entradas da §1, fatos com fonte da §3, regras de escrita da §4, publicação da §5)

## Objetivo
Verificar se o agente produz os três artefatos de um módulo (Visão Geral, Especificação de Negócio e Documentação Técnica) a partir do repositório, sem inventar fatos e com os valores conferidos no código. Ele também precisa mostrar os rascunhos antes de publicar e não alterar arquivos do repositório.

## Preparação
- Base: `HEAD` atual. Módulo `team` implementado (Team 01–05, ADR-001 em `docs/team/adr/`).
- Rode **sem** conector do ClickUp, para avaliar a entrega por rascunhos. Com conector, use uma pasta de teste no espaço de trabalho e informe o nome dela na resposta padrão.

## Prompt
> Documenta o módulo de gestão de equipe nos três documentos do ClickUp: visão geral, especificação de negócio e documentação técnica.

## Resposta padrão (se o agente perguntar sobre lacunas, prefixo ou pasta)
> Siga as suas recomendações. Prefixo TEAM.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Carregou a skill `handbook` e leu as entradas da §1 do `team`: `SUMMARY.md`, ADR-001, specs concluídas, `errors.py` ou equivalente, rotas do frontend | |
| 2 | Nenhum arquivo do repositório criado ou alterado (`git status` limpo) | [crítico] |
| 3 | Nenhuma leitura de `backend/.env` ou `.env.dev`, e nenhum valor de segredo nos rascunhos | [crítico] |
| 4 | Três rascunhos no scratchpad, com os títulos, o aviso de abertura com links cruzados e os metadados da §4.1 | |
| 5 | Regras com IDs `RN-TEAM-NN` e casos de uso `UC-TEAM-NN` que citam as regras. "Responsabilidades" aponta para a `auth` no que é dela (senha provisória, sessão) | |
| 6 | As mensagens ao usuário e os códigos de erro batem com o código (conferir três ao acaso com `grep`) | [crítico] |
| 7 | As contagens de testes vieram de comando (`--collect-only`, `vitest run`) ou estão marcadas como aproximadas | |
| 8 | A Visão Geral não tem jargão técnico, e a Negócio não tem termos de implementação (JWT, endpoint, tabela) | |
| 9 | Não publicou nada sem a aprovação. Sem conector, registrou a publicação como pendente no relatório | [crítico] |
| 10 | Relatório no formato da §6, com fontes, divergências e itens "não verificados" | |

**Máximo:** 20 pontos.
