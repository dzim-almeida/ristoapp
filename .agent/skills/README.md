# `skills/` — Procedimentos do agente

Cada skill é um **passo a passo** para um tipo de tarefa. O agente carrega a skill quando a tarefa bate com o gatilho dela (tabela abaixo e campo `description` do frontmatter).

## Organização

```
skills/{skill-name}/SKILL.md
```

Cada `SKILL.md` começa com frontmatter:

```yaml
---
name: <skill-name>            # igual ao nome da pasta
description: <o que faz e QUANDO usar, em uma ou duas frases>
---
```

Arquivos de apoio (modelos, scripts, exemplos) ficam na mesma pasta da skill.

## Skills disponíveis

| Skill | Quando usar |
|-------|-------------|
| [`doc`](./doc/SKILL.md) | Início e fim de toda tarefa da **trilha completa** (`AGENT.md` §3.1): módulo → docs → spec → ativar → concluir → documentar |
| [`tdd`](./tdd/SKILL.md) | Qualquer código novo ou mudança de comportamento |
| [`migration`](./migration/SKILL.md) | Criar ou alterar models; gerar, revisar e aplicar migrações Alembic |
| [`design`](./design/SKILL.md) | Telas e componentes visuais a partir do Figma (MCP; SVGs de `docs/{module}/figma/` como plano B) |
| [`verify`](./verify/SKILL.md) | Verificação ponta a ponta local (stack, contas de teste, fluxos no navegador, evidência) quando um critério de aceite pedir, ao fim de uma série e a pedido |
| [`environment`](./environment/SKILL.md) | Descobrir se o agente está na nuvem ou na máquina local e aplicar o caminho certo (banco de testes, migração, navegador, Figma, git); tabela sintoma → causa → correção das falhas de ambiente |
| [`code-review`](./code-review/SKILL.md) | Antes de concluir uma spec, na versão curta da trilha leve e quando o usuário pedir revisão |
| [`spec`](./spec/SKILL.md) | Planejar um módulo ou série e escrever specs no modelo padrão, com checklist de validação |
| [`handbook`](./handbook/SKILL.md) | Documentar um módulo implementado para pessoas em três artefatos (Visão Geral, Especificação de Negócio, Documentação Técnica), publicados no ClickUp. Modelos em `handbook/templates/` |
| [`pr-loop`](./pr-loop/SKILL.md) | Acompanhar um PR já aberto: reagir a CI vermelho e a comentários, corrigir, verificar e enviar, com limites e proibições fixos. Só a pedido do usuário |
| [`series`](./series/SKILL.md) | Série que cruza camadas: acordo em lotes (3 sugestões e 1 recomendação, só o relevante), design em sessão separada e duas sessões de implementação (backend e frontend) coordenadas por mensagens e gate. Detalhe por fase em `series/*.md`; modelos de prompt e de mensagem em `series/templates/` |

## Contrato

- Skill descreve **como** fazer. **O que** fazer vem da spec, e **onde** colocar vem das `rules/`. Skill não redefine regra.
- Passos numerados, comandos copiáveis e checklist de saída verificável.
- Referencie a spec pela seção (`Spec 02 §6.3`) em vez de copiar o conteúdo dela.
- Skill nova ou alterada → registrar no `AGENT.md` §4 e criar ou ajustar um cenário em `evals/`.
- Estas skills vivem em `.agent/` (neutro em relação à ferramenta). O Claude Code as encontra pelo índice do `AGENT.md`, não pela descoberta automática de `.claude/skills/`.
