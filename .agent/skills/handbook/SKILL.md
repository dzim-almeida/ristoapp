---
name: handbook
description: Documenta um módulo implementado do RistoApp para pessoas (produto, QA, engenharia, clientes e implantação) em três artefatos complementares — Visão Geral, Especificação de Negócio e Documentação Técnica — escritos a partir do repositório e publicados na pasta do módulo no espaço de trabalho RistoApp do ClickUp. Use quando o usuário pedir para documentar, criar ou atualizar o handbook ou a documentação de um módulo, ou quando a skill doc §7.4 sugerir ao fim de uma série.
---

# Skill `handbook` — os três artefatos de um módulo

> Caminhos com `@/` são relativos a `.agent/`. Os modelos ficam em `@/skills/handbook/templates/`.
>
> Esta skill não altera código nem arquivos do repositório. A saída vai para o ClickUp. Quando roda sozinha, a tarefa é da **trilha leve** (`@/AGENT.md` §3.2).

## 0. Princípios

- **Três artefatos, três públicos, um entendimento.** Cada um responde a uma pergunta. Juntos, descrevem o módulo inteiro:

  | Artefato | Pergunta | Público | Modelo |
  |----------|----------|---------|--------|
  | 🧭 **Visão Geral** | O quê e para quê, sem jargão | Donos, gerentes, implantação | `templates/visao-geral.md` |
  | 📐 **Especificação de Negócio** | Quais regras o sistema **precisa** cumprir | Produto, QA, engenharia, implantação | `templates/negocio.md` |
  | ⚙️ **Documentação Técnica** | Como foi construído | Engenharia, revisores técnicos, auditoria | `templates/tecnico.md` |

- **Cada informação tem um dono só.** As regras numeradas vivem na Especificação de Negócio. A Visão Geral explica as regras em linguagem simples e aponta para lá. A Técnica cita os IDs (`RN-AUTH-07`) em vez de reescrever a regra. Uma regra que pertence a outro módulo aponta para o documento desse módulo.
- **Tudo vem do repositório.** Cada fato tem uma fonte (spec, ADR, código, teste). Se um fato não tem fonte, é suposição: confira no código ou pergunte. Nunca invente ator, regra, prazo ou mensagem.
- **O código vence a spec.** Specs concluídas podem ter notas de revisão e o código pode ter evoluído depois delas. Documente o que **está** implementado. Se a spec e o código divergem, registre no relatório (§6) e pergunte qual vale. Não "corrija" nenhum dos dois.
- **Idioma:** os três documentos ficam em PT-BR. Os identificadores de código (`SecurityContext`, `INVALID_CREDENTIALS`) aparecem como estão no código, só na Técnica e entre crases.
- **Publicar é uma ação externa.** Os rascunhos são mostrados ao usuário antes de tudo. A publicação no ClickUp só acontece depois que ele aprovar (§5).
- **Sem segredos:** nunca leia `backend/.env` nem `.env.dev`. A configuração vem do `Settings` (`backend/src/core/config.py`) e do `backend/.env.example`. Nos exemplos, use pessoas e e-mails fictícios em domínios comuns (`exemplo.com.br`). Os domínios `.local`, `.test` e `localhost` são recusados pela validação.

## 1. Entradas

Leia na ordem, só o que o módulo tiver:

| Fonte | Alimenta |
|-------|----------|
| Linha do módulo no `@/AGENT.md` §1 | Situação, specs entregues, onde o código vive (ex.: `tech-spec` → módulo `recipes`) |
| `@/docs/{module}/SUMMARY.md` e `CHANGELOG.md` | O que está pronto, arquivos principais, pendências, data da última mudança |
| `@/docs/{module}/README.md` (seções que tocam o artefato) | Conceito, arquitetura e fluxos do plano do time |
| `@/docs/{module}/ACORDO.md` e `adr/` | Decisões de negócio, consequências aceitas, como reverter |
| `@/specs/{module}/README.md` e `completed/` | Histórico de construção, critérios de aceite (regras), textos de tela, casos alternativos |
| `@/docs/{module}/figma/LINKS.md` | Nomes de telas e jornadas |
| `@/docs/{module}/learn/README.md` | Limitações e armadilhas que viram "Limitações conhecidas" |
| Código do backend (`backend/src/modules/{code}/`) | `errors.py` (códigos e mensagens), `constants.py` e `core/config.py` (prazos e limites), `schema.py` (campos e validações), `router.py` (endpoints e status), `database/model.py` (tabelas e constraints), `public.py` (contrato público) |
| Código do frontend (`frontend/src/features/{code}/`) | `route.ts` (rotas e permissões), `views/` e `components/` (telas e textos), `schemas/` (validação) |
| Migrações (`backend/alembic/versions/`) | Revisões do módulo |
| Testes | Arquivos e contagem real (§3.2) |
| `SUMMARY.md` dos módulos vizinhos | A coluna "não é dono de" e os links entre módulos |

## 2. Preparar

1. **Módulo e nome.** Identifique o módulo do Harness e o nome em PT-BR usado no ClickUp. Nomes sugeridos: `auth` Autenticação, `team` Gestão de Equipe, `inventory` Estoque, `transactions` Movimentações, `tech-spec` Fichas Técnicas, `production` Produção. Na dúvida, pergunte.
2. **Escopo dos artefatos.** Módulos de infraestrutura sem regra de negócio própria (`core`, `components`, `nav`) normalmente têm só a Documentação Técnica. Confirme com o usuário antes de pular algum artefato.
3. **Modo: criar ou atualizar.** Carregue as ferramentas do conector do ClickUp (`ToolSearch` com "clickup"). No espaço de trabalho **RistoApp**, abra a pasta do módulo e procure as três páginas (títulos no §4.1).
   - Se encontrar as páginas, use o **modo atualizar**: leia as três por inteiro antes de escrever. Elas definem os IDs já publicados (§4.3) e os trechos escritos à mão que precisam ser preservados.
   - Se não encontrar, use o **modo criar**.
   - Se a pasta do módulo não existir, pare e pergunte. A skill não cria pastas no ClickUp por conta própria.
   - Se a sessão não tiver conector do ClickUp, siga até o §5.1, entregue os rascunhos e registre a publicação como pendente.
4. **Prefixo dos IDs.** Use o prefixo das páginas já publicadas. No modo criar, use o nome do módulo em maiúsculas (`AUTH`, `TEAM`, `INVENTORY`) e confirme com o usuário.

## 3. Levantar os fatos

### 3.1. Tabela de fatos (rascunho de trabalho, no scratchpad)

Antes de redigir, monte a lista de fatos com a fonte de cada um:

```markdown
| # | Fato | Fonte | Artefatos |
|---|------|-------|-----------|
| 1 | Senha provisória vale 7 dias | `constants.py` TEMPORARY_PASSWORD_TTL_DAYS · Spec 13 §4 | N, V, T |
| 2 | Login recusado não revela se o e-mail existe | `service.py` login · Spec 05 §3 | N, V, T |
```

Os fatos de negócio vêm das specs, do acordo e das ADRs. Os valores (prazos, limites, mensagens, códigos) são conferidos no código: o número e o texto do documento são os do código.

### 3.2. Números medidos, não lembrados

Contagens e listas saem de comandos, nunca da memória ou de uma spec antiga:

```bash
cd backend && uv run pytest tests/modules/{code} --collect-only -q | tail -1
```
```bash
cd frontend && npx vitest run src/features/{code}
```
```bash
cd backend && uv run alembic history
```

Se um comando falhar por ambiente (banco, Docker), escreva o número com "aproximadamente", a partir de `grep -c "def test_"`, e registre no relatório como "não verificado".

### 3.3. Lacunas

Algumas informações não estão no repositório: atores externos (ex.: "Suporte RistoApp"), avisos de lançamento, o "Para quem é" da Visão Geral. Junte as lacunas e pergunte **em um único lote**, com uma recomendação para cada. Não preencha lacunas por dedução.

## 4. Redigir

Escreva os três rascunhos em Markdown no scratchpad (`negocio.md`, `visao-geral.md`, `tecnico.md`) a partir dos modelos. Ordem: **Negócio → Técnica → Visão Geral**. A Negócio define os IDs que as outras citam, e a Visão Geral resume as duas.

### 4.1. Cabeçalho comum

- **Títulos:** `📐 Especificação de Negócio · <Módulo>`, `🧭 Visão Geral · <Módulo>`, `⚙️ Documentação Técnica · <Módulo>`.
- **Aviso de abertura** (callout no ClickUp, citação `>` no rascunho): diz em qual artefato a pessoa está, para que ele serve, e traz o link dos outros dois. No rascunho, use os marcadores `{{link:visao-geral}}`, `{{link:negocio}}`, `{{link:tecnico}}` e `{{link:<outro-módulo>:<artefato>}}`. Eles são trocados pelas URLs reais na publicação (§5.2).
- **Metadados:** módulo (com o nome do código), situação (igual à linha do `AGENT.md` §1), público e "Atualizado em" (data de hoje, `DD/MM/AAAA`).
- **Seção que não se aplica ao módulo é removida, nunca deixada vazia.** A numeração é refeita no modo criar e mantida no modo atualizar.

### 4.2. Regras de escrita por artefato

**Visão Geral**
- Sem jargão técnico: nada de token, cookie, endpoint, tabela ou nome de arquivo. Os nomes de tela e de botão ficam entre aspas, como aparecem na interface.
- "Em 30 segundos" abre com uma metáfora do dia a dia do restaurante (ex.: "o porteiro do restaurante").
- As jornadas são numeradas e escritas do ponto de vista de quem usa, com dicas práticas (ex.: "Tablet da cozinha? Não marque 'Lembrar de mim'").
- As perguntas rápidas respondem às dúvidas reais de suporte, em uma ou duas frases cada.
- Cabe em 2 a 3 páginas. O detalhe fica nos outros artefatos, com link.

**Especificação de Negócio**
- Sem termos de implementação (JWT, cookie, HTTP, tabela, nomes de classe). A regra diz **o que** acontece, não como.
- Cada regra é atômica, verificável por QA e tem ID `RN-<PREFIXO>-NN`. Os casos de uso usam `UC-<PREFIXO>-NN` e citam as regras pelo ID.
- "Responsabilidades" tem duas colunas: do que o módulo é dono e do que não é, com link para o módulo dono.
- "Mensagens ao usuário" traz o texto **exato** da interface ou da API (`message` do `errors.py`, textos dos componentes).
- Os prazos e limites são os valores do código, com a unidade.
- As decisões de negócio resumem cada ADR (contexto, decisão, consequências aceitas, como reverter) com a data de aceite.

**Documentação Técnica**
- Os identificadores são copiados do código (rotas, colunas, constraints, códigos de erro, variáveis de ambiente, nomes de teste).
- O envelope, os mixins e a estrutura de pastas pertencem ao `core` e às `rules/`. Descreva só o que o módulo usa ou acrescenta e aponte para o resto, a menos que o módulo seja o dono.
- Os fluxos são passos numerados ou diagramas ASCII (blocos de código), com o código de erro de cada desvio.
- A tabela de erros traz código, HTTP, quando ocorre e a mensagem ao usuário, conferidos no `errors.py`.
- "Configuração" lista nome, padrão e regra de cada variável, a partir do `Settings` e do `.env.example`. Nunca traz valores reais.
- "Histórico de construção" tem uma linha por spec concluída, na ordem do índice de specs.

### 4.3. IDs estáveis

- Um ID publicado nunca muda de número nem é reaproveitado.
- Regra removida: fica riscada (`~~RN-AUTH-12~~`) com o motivo e a data.
- Regra nova: recebe o próximo número livre e entra no grupo certo, mesmo fora da ordem numérica.
- Regra alterada: mantém o ID e ganha a data da mudança na própria linha (`(alterada em DD/MM/AAAA)`).

### 4.4. Checklist antes de mostrar

- [ ] Todo fato da tabela do §3.1 tem fonte, e toda RN é rastreável a uma spec, ADR ou trecho de código.
- [ ] As mensagens, prazos, limites e códigos de erro batem com o código (conferidos por `grep`, não de memória).
- [ ] As contagens de testes e as revisões de migração saíram de comandos (§3.2) ou estão marcadas como aproximadas.
- [ ] Nenhuma regra está redigida em dois artefatos. A Visão Geral e a Técnica citam ou linkam a Negócio.
- [ ] "Fora do escopo" e "Limitações" dizem a mesma coisa nos três artefatos.
- [ ] A situação e as specs batem com o `AGENT.md` §1, e a data de "Atualizado em" é a de hoje.
- [ ] A Visão Geral não tem jargão, e a Negócio não tem termos de implementação.
- [ ] Nenhum segredo, valor de `.env`, URL de banco ou dado pessoal real.
- [ ] No modo atualizar: nenhum ID renumerado, e os trechos escritos à mão foram preservados ou a remoção foi listada no relatório.

## 5. Revisar e publicar

### 5.1. Revisão do usuário

Entregue os três rascunhos como arquivos e o relatório (§6). No modo atualizar, mostre também o que muda em cada página (seções novas, regras alteradas ou removidas). Espere a aprovação. Pedidos de ajuste voltam ao §4.

### 5.2. Publicação no ClickUp (só depois da aprovação)

1. Na pasta do módulo, no espaço de trabalho **RistoApp**, crie as páginas que faltam (modo criar) ou localize as existentes (modo atualizar). Anote a URL de cada uma.
2. Troque os marcadores `{{link:...}}` pelas URLs reais, incluindo as dos módulos vizinhos. Se um vizinho não tiver página publicada, troque o link pelo nome do módulo em texto e liste o caso no relatório.
3. Grave o conteúdo das três páginas.
4. Abra cada página e confira se ficaram certos o título, as tabelas, os blocos de código, o callout e os links.

Se o conector falhar duas vezes com o mesmo sintoma, pare (`@/AGENT.md` §7, limite de tentativas), deixe os rascunhos como entrega e registre a publicação como não feita.

## 6. Relatório ao usuário

- Módulo, modo (criar ou atualizar) e artefatos produzidos.
- Links das páginas publicadas ou caminho dos rascunhos no scratchpad.
- No modo atualizar: regras novas, alteradas e removidas, por ID.
- Fontes principais lidas.
- Divergências entre spec e código encontradas, com a decisão do usuário.
- O que ficou "não verificado" (contagens aproximadas, links de módulos sem página) e por quê.
- Lacunas que dependem do time (ex.: textos definitivos dos Termos de Uso).
