---
name: spec
description: Planeja um módulo ou uma série nova e escreve as specs do RistoApp, do plano do time (RFC) ao acordo de decisões numeradas, ADR quando uma premissa muda, specs no modelo padrão, índice e roteiro. Inclui o checklist que valida cada spec contra o código e as regras antes de entregá-la. Use quando o usuário pedir para planejar um módulo, escrever, revisar ou dividir uma spec, ou quando a tarefa não tiver spec (skill doc §1).
---

# Skill `spec` — do plano às specs

> Caminhos com `@/` são relativos a `.agent/`.

## 0. Princípios

- A spec diz **o que** fazer, com as decisões já fechadas. Quem implementa não deveria precisar escolher nada.
- **O agente propõe, o usuário decide.** Toda escolha vem com uma recomendação e o motivo. Pergunta em lote pequeno, nunca uma lista de vinte. Numa série que cruza camadas, a condução do acordo (lotes, 3 opções e 1 recomendação, só o relevante), o design em sessão separada e a coordenação das sessões de implementação seguem a skill [`series`](../series/SKILL.md); esta skill continua dona do formato das specs.
- **Uma spec por vez:** escreva, entregue, espere a aprovação e só então escreva a próxima. A aprovação de uma spec pode mudar as seguintes.
- Planejar não é implementar. Nenhum código de produção nesta skill. Um teste descartável no scratchpad para conferir o comportamento de uma biblioteca é permitido (§4).
- A spec é em PT-BR. **Os exemplos de código seguem o `AGENT.md` §7:** identificadores, comentários, logs e mensagens de exceção em inglês; só o texto exibido ao usuário final fica em PT-BR.
- Por que esta skill existe: das 82 notas de revisão das specs até 2026-10-05, boa parte corrigia a própria spec (arquivo esquecido, exemplo em PT-BR, conflito com regra, caminho errado, limitação de biblioteca). O checklist da §4 vem dessas revisões.

## 1. Entradas

Leia antes de propor qualquer coisa:

| Fonte | Para quê |
|-------|----------|
| `@/docs/{module}/README.md` | Plano do time (RFC). É do time: o agente só **propõe** mudanças nele |
| `@/docs/{module}/figma/LINKS.md` | Frames com `node-id`, se houver tela |
| `@/docs/{outro}/SUMMARY.md` dos módulos tocados | O que já existe e o contrato público (`public.py`, stores, rotas) |
| `@/rules/` | Arquitetura, contrato da API, convenções. A spec não pode contrariá-las sem decisão explícita |
| Código atual | Os arquivos que a spec vai alterar, abertos de verdade, não supostos |

Sem plano do time: pergunte o objetivo, os usuários e o que fica fora. Não invente escopo.

## 2. Fluxo

### 2.1. Levantar os fatos do sistema

Liste os fatos que limitam as decisões, cada um com a fonte (`Spec 08 §4.1`, arquivo). Exemplo do `team`: "o `SecurityContext` vem só do JWT, sem consulta ao banco (Spec 08 §4.1)". Fato sem fonte é suposição: confira no código.

### 2.2. Acordo de decisões

Arquivo `@/docs/{module}/ACORDO.md`. O do `team` (`@/docs/team/claude/MEMORY.md`, nome anterior a esta skill) é o exemplo de referência.

```markdown
# Acordo — <módulo>

_Última atualização: YYYY-MM-DD · Status: em discussão | fechado_

## 1. Contexto
### 1.1. Material lido
### 1.2. Fatos do sistema que moldaram as decisões
## 2. Decisões            (numeradas e agrupadas: arquitetura, segurança, regras de negócio, contrato da API, frontend)
## 3. Consequências       (o que cada decisão muda em telas, fluxos e dados)
## 4. Endpoints e códigos de erro
## 5. Mapeamento das specs (ordem, arquivo, camada, conteúdo, depende de)
## 6. Pontos pendentes
## 7. Fora do escopo (registrado)
```

- Decisão numerada nunca muda de número. Removida, fica riscada (`~~18~~`) com o motivo.
- Marque **(corrigido)** quando o usuário mudar a recomendação. As specs citam as decisões pelo número.

### 2.3. ADR, quando uma premissa muda

Se uma decisão contraria o `AGENT.md`, uma regra ou o comportamento de um módulo já implementado (ex.: [ADR-001](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md), funcionário em uma só empresa), escreva `@/docs/{module}/adr/ADR-NNN-TITULO.md` com contexto, decisão, consequências, alternativas descartadas e como reverter. Aprovada a ADR, proponha na mesma tarefa a atualização do `AGENT.md` ou da regra afetada.

### 2.4. Dividir em specs

- Uma spec por **camada** (backend e frontend separados) e por **entrega testável**.
- Componentes base novos vão para uma spec da série UI (`@/specs/components/`), não para a spec da tela.
- Mudança no contrato de outro módulo (ex.: funções novas no `public.py` do `auth`) é spec **desse** módulo.
- Ordene pelas dependências. Nome: `SPEC-NN-TEMA-MODULO.md`.

### 2.5. Escrever cada spec

Use o modelo da §3, rode o checklist da §4 e entregue ao usuário com as perguntas que sobraram. Só depois da aprovação passe à próxima.

### 2.6. Índice, docs e registro do módulo

- `@/specs/{module}/README.md`: mapa (spec, arquivo, camada, situação, entrega), dependências (diagrama `mermaid`), endpoints com a seção de cada spec e referências. Modelo: `@/specs/team/README.md`.
- Módulo novo: linha em `@/specs/README.md` e na tabela do `AGENT.md` §1; pasta `@/docs/{module}/` com `README.md` e `learn/` (contrato de `@/docs/README.md`).

### 2.7. Roteiro, quando a série cruza módulos

`@/specs/{module}/ROTEIRO-IMPLEMENTACAO.md` (modelo: `@/specs/team/ROTEIRO-IMPLEMENTACAO.md`):

- tabela de passos (spec, módulo da skill `doc`, camada, depende de, skills);
- por passo: pontos de atenção, perguntas que precisam de resposta antes de implementar e "**Pronto quando:** N casos passam e ...";
- **verificação final ponta a ponta:** fluxos e resultado esperado, executados com a skill `verify`;
- branches e entrega (`AGENT.md` §7: uma branch por série).

## 3. Modelo da spec

```markdown
# <Módulo> NN — <Título>

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) · ou Frontend (Vue 3 + TypeScript) |
| Dependências | <specs> |
| Bloqueia     | <specs> |
| Referência   | [acordo](...) decisões N, M; [ADR-NNN](...); Figma <frame> (`node-id`) |

## 1. Objetivo
## 2. Escopo
**Dentro do escopo** · **Fora do escopo** (com onde ficou registrado)
## 3. Arquivos afetados
| Arquivo | Ação (criar · alterar · remover) | O quê |
## 4. Contrato da API          (backend: rotas, corpos, respostas, erros por ação)
   ou Contrato consumido       (frontend: endpoints e códigos de erro que a tela trata)
## 5. Schemas
## 6. Especificação técnica    (uma subseção por arquivo ou função, com o trecho esperado)
## 7. Decisões desta spec      (numeradas, com o motivo)
## 8. Ajustes em outras specs  (notas de revisão a aplicar, se houver)
## 9. Critérios de aceite      (checkbox, cada um verificável por teste, comando ou inspeção)
## 10. Casos de teste          (por arquivo de teste, numerados)
```

Spec de frontend acrescenta, antes do contrato: **Inventário do Figma** (o que o frame mostra e o que é sobra de design), **Estrutura de arquivos**, **Rota e navegação**; e, depois dos schemas: **Dados** (service, consultas), **Componentes**, **Ações e erros** (código da API → mensagem na tela).

- **Status:** `Backlog` → `Em andamento (desde YYYY-MM-DD)` → `Concluída (YYYY-MM-DD) — revisão N` (skill `doc`).
- **Revisões** entram no topo, abaixo do cabeçalho: `> **Revisão N (YYYY-MM-DD) — <tema> (<origem>):** ...`. Spec aprovada nunca é editada em silêncio (`@/specs/README.md`).

## 4. Checklist antes de entregar a spec

Cada item vem de uma revisão que poderia ter sido evitada.

- [ ] **Arquivos afetados conferidos no código.** Abra cada arquivo. Para cada símbolo renomeado ou alterado, `grep` em `src/`, `tests/`, `alembic/env.py`, `docker-compose.yml` e `conftest.py` atrás de quem mais o usa (Spec 01 rev. 4: `env.py` e compose quebrados pela troca de variáveis).
- [ ] **Testes existentes que a mudança quebra** listados, com o que fazer com cada um (Auth 13 rev. 1: três testes que a nova constraint tornou impossíveis).
- [ ] **Exemplos de código em inglês**, salvo o texto de tela (Spec 01 rev. 4).
- [ ] **Aderência às regras:** camadas e `public.py` (`backend-architecture`), isolamento por `company_id`, `api-contract` (rotas, status, paginação, erros), convenções de frontend e padrões de teste da skill `tdd` (Spec 01 §9 pedia `TestClient`, contra `httpx.AsyncClient` da regra).
- [ ] **Comportamento de biblioteca conferido** quando a spec depende dele. Na dúvida, um teste descartável no scratchpad (Team 01 rev. 1: o FastAPI aceita um só query model por rota).
- [ ] **Links e caminhos existem** (`ls` em cada um): Figma em `docs/{module}/figma/` (UI-03, NAV-01: `docs/layout/figma` não existia), `adr/` (não `adrs/`).
- [ ] **Nada "a critério da implementação".** Toda escolha tem recomendação fechada ou vira pergunta ao usuário antes da entrega (Team 03 §6.4).
- [ ] **Textos de tela exatos** (do Figma ou aprovados) e **exemplos fictícios**, nunca dados de uma pessoa real (Spec 11 rev. 6).
- [ ] **Critérios de aceite verificáveis nesta máquina** (Windows, Docker): nenhum preso a um SO indisponível (Spec 01, critério do `fastapi dev`). Fluxo que só se vê no navegador fica marcado para a skill `verify`.
- [ ] **Casos de teste numerados**, cobrindo erros, limites, isolamento de tenant (todo módulo de negócio) e concorrência quando há regra de corrida.
- [ ] **Dependências e "Bloqueia"** coerentes com o índice e com o acordo.

## 5. Saída para o usuário

```markdown
### Spec <id> — pronta para revisão
- Arquivo: <caminho>
- Decisões do acordo cobertas: <números>
- Perguntas antes da aprovação: <lista, cada uma com a recomendação>
- Checklist §4: ok · ou <item> pendente porque <motivo>
- Próxima spec da série: <id>
```
