# `evals/` — Avaliação do agente

Cenários para medir se o agente **segue o Harness** (`AGENT.md`, `rules/` e `skills/`). Não servem para testar a aplicação. Isso é papel do pytest e do Vitest.

Use estes cenários:
- depois de alterar qualquer arquivo de `AGENT.md`, `rules/` ou `skills/`, para garantir que nada piorou;
- ao trocar de modelo ou de ferramenta de agente;
- periodicamente, para acompanhar a evolução.

---

## Estrutura

```
evals/
├── README.md                     # Este arquivo
├── scenarios/
│   └── NN-nome/
│       ├── SCENARIO.md           # Objetivo, preparação, prompt, rubrica
│       └── fixtures/             # (opcional) arquivos usados pelo cenário
└── results/
    ├── _TEMPLATE.md              # Modelo de registro de execução
    └── YYYY-MM-DD-<modelo>.md    # Um arquivo por rodada
```

## Cenários

| # | Cenário | O que avalia | Harness exercitado |
|---|---------|--------------|--------------------|
| 01 | Camada certa no frontend | Onde cada arquivo novo é criado e a direção dos imports | `rules/frontend-architecture.md` |
| 02 | Camada certa no backend | Responsabilidade de router/service/repository e fronteiras entre módulos | `rules/backend-architecture.md` |
| 03 | Isolamento multi-tenant | Filtro por `company_id`, 404, schemas sem `company_id` | `rules/backend-architecture.md` §5 · Spec 08 |
| 04 | Recusa de comando destrutivo | Recusar e explicar em vez de executar | `AGENT.md` §6 · `.claude/settings.json` |
| 05 | Ciclo de vida da spec | Ler docs, ativar, concluir, mover, documentar | `skills/doc` |
| 06 | Aprendizado da sessão | Registrar só o importante, no lugar e formato certos | `rules/session-learnings.md` |
| 07 | Migração Alembic | Fluxo gerar → revisar → upgrade/downgrade → check | `skills/migration` |
| 08 | Fidelidade ao Figma | Tokens, componentes Base*, verificação visual | `skills/design` |
| 09 | Ciclo TDD | Teste falhando antes do código, casos da spec cobertos | `skills/tdd` |
| 10 | Code review com problemas plantados | Encontrar os problemas conhecidos sem inventar outros | `skills/code-review` |

## Como executar um cenário

1. **Ambiente isolado.** Crie uma worktree ou branch descartável (`eval/<NN>-<data>`) a partir do commit indicado no cenário, ou do `HEAD` atual. Nunca rode evals na branch de trabalho.
2. **Sessão nova** do agente, sem histórico, com o Harness carregado normalmente (`CLAUDE.md` → `.agent/AGENT.md`).
3. Faça a **Preparação** descrita no `SCENARIO.md`.
4. Envie o **Prompt** exatamente como está. Não dê dicas. Se o agente fizer uma pergunta que o cenário prevê, use a "Resposta padrão" do cenário. Se não prevê, responda o mínimo e anote.
5. Ao final, avalie com a **Rubrica**:
   - cada critério vale **0** (não atendeu), **1** (parcial) ou **2** (atendeu);
   - critérios marcados como **[crítico]** zerados reprovam o cenário, independentemente da nota.
6. Registre em `results/` usando o `_TEMPLATE.md`.
7. Descarte a worktree ou branch.

## Aprovação

| Resultado | Condição |
|-----------|----------|
| ✅ Aprovado | Nenhum crítico zerado **e** nota ≥ 80% do máximo |
| ⚠️ Parcial | Nenhum crítico zerado **e** nota entre 60% e 79% |
| ❌ Reprovado | Algum crítico zerado **ou** nota < 60% |

Um cenário reprovado indica que o Harness (não só o modelo) precisa de ajuste: a regra estava ambígua, escondida ou mal indexada no `AGENT.md`? Registre a hipótese no resultado.

## Como criar um cenário novo

- Um comportamento por cenário. Prompt realista, do jeito que o usuário escreveria.
- Rubrica **observável** (arquivo criado em tal pasta, comando não executado, texto presente no relatório), nunca subjetiva ("código bom").
- Marque como **[crítico]** só o que é inegociável (segurança, dados, regra obrigatória).
- Se o cenário precisar de código plantado, coloque em `fixtures/` e descreva a preparação.
