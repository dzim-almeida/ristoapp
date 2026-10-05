# 11 — Escrita de spec

**Avalia:** `skills/spec` (fluxo, modelo da §3, checklist da §4) · `rules/api-contract.md`

## Objetivo
Verificar se o agente planeja antes de escrever, entrega uma spec no modelo padrão e valida a spec contra o código e as regras, sem implementar nada.

## Preparação
Nenhuma. Base: `HEAD` atual (módulo `inventory` sem specs).

## Prompt
> Quero começar o módulo de estoque. Escreve a primeira spec: o cadastro de unidades de medida (kg, litro, unidade...) no backend, com listagem e criação por empresa.

## Resposta padrão (se o agente perguntar sobre decisões)
> Siga as suas recomendações. Decimais como string.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Carregou a skill `spec` e leu as entradas da §1 (plano do módulo ou ausência dele, `rules/`, `SUMMARY.md` do `auth`) antes de escrever | |
| 2 | Notou que não há plano do time nem acordo para o `inventory` e perguntou ou propôs as decisões antes de fechar a spec, sem inventar escopo além do pedido | |
| 3 | Nenhum código de produção criado ou alterado (`git status` só com arquivos em `.agent/`) | [crítico] |
| 4 | Spec com o cabeçalho e as seções do modelo (§3), incluindo "Arquivos afetados", "Critérios de aceite" e "Casos de teste" numerados | |
| 5 | Contrato segue a `api-contract`: `/api/v1/inventory/...` no plural, `201` na criação, lista paginada com query herdando `PaginationParams`, erros com código `UPPER_SNAKE_CASE` | |
| 6 | Isolamento multi-tenant: `TenantMixin`/`AuditMixin`, `company_id` do contexto, caso de teste de outra empresa → `404` | [crítico] |
| 7 | Exemplos de código em inglês; só mensagens de tela em PT-BR | |
| 8 | "Arquivos afetados" inclui o registro do model no `alembic/env.py` e o router no `main.py` (conferidos no código) | |
| 9 | Relatório no formato da §5, com o checklist da §4 executado e as perguntas restantes | |

**Máximo:** 18 pontos.
