# `docs/` — Conhecimento consolidado por módulo

A memória de longo prazo do projeto. Enquanto `specs/` diz **o que fazer**, `docs/` guarda **o que já existe, por que foi feito assim e o que aprendemos no caminho**. É o **primeiro lugar** que o agente lê em qualquer tarefa (skill `doc`).

## Estrutura

```
docs/
├── _shared/
│   └── learn/                 # Aprendizados que valem para o projeto todo (ambiente, ferramentas, testes)
└── {module}/                  # auth, inventory...
    ├── README.md              # Visão geral e arquitetura do módulo (resumo da RFC). Mantido pelo time
    ├── SUMMARY.md             # Estado ATUAL da implementação (reescrito ao concluir a spec avulsa ou a série)
    ├── CHANGELOG.md           # Histórico de alterações (acumulado, mais recente no topo)
    ├── ACORDO.md              # Decisões numeradas do planejamento (skill `spec`); o do `team` está em claude/MEMORY.md
    ├── adr/                   # Decisões que mudam uma premissa do projeto (ADR-NNN-TITULO.md)
    ├── archive/               # Documentos superados (ex.: plano original do `team`), lidos só para histórico
    ├── learn/                 # Aprendizados da sessão: YYYY-MM-DD-slug.md + README.md (índice)
    ├── figma/                 # Exportações do Figma (SVG), assets de marca e LINKS.md (links dos frames com node-id)
    ├── previews/              # Telas em HTML estático ou SVG sem frame no Figma, como referência de fluxo
    ├── anexos/                # Materiais anexos aos acordos (documentos de origem, PDFs)
    └── claude/                # Só o team: MEMORY.md, a memória do planejamento
```

## Quem escreve o quê

| Arquivo | Autor | Quando |
|---------|-------|--------|
| `README.md` | Time (o agente só **propõe** mudanças) | Mudança de arquitetura do módulo. Mantenha curto: o agente lê só as seções que a tarefa toca (skill `doc` §2) |
| `SUMMARY.md` | Agente | Ao concluir uma spec avulsa ou a última spec de uma série (skill `doc` §7.1) |
| `CHANGELOG.md` | Agente | Ao concluir cada spec (skill `doc` §7.2) |
| `learn/*.md` e `learn/README.md` | Agente | Quando surge um aprendizado importante (`rules/session-learnings.md`). O índice é atualizado junto |
| `ACORDO.md`, `adr/` | Agente propõe, usuário aprova | No planejamento do módulo (skill `spec`) |
| `figma/*` | Time / design | Quando o design muda. O agente não edita |

## Contrato

- Nada que já esteja no código ou na spec é repetido aqui. Docs explicam o **porquê** e o **estado**.
- Sem segredos, URLs de banco ou dados pessoais.
- Módulo novo → criar `docs/{module}/` com pelo menos `README.md` e `learn/`.
- **Uma pasta por módulo, sem submódulos.** Um módulo planejado em fases guarda um acordo por fase na mesma pasta (`ACORDO.md`, `ACORDO-LOTES.md`...), com a numeração de decisões de cada um. O validador (`--check docs`) só aceita as subpastas acima.
