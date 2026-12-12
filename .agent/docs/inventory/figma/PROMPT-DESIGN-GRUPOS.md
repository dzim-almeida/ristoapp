# Prompt da sessão de design — Grupos de insumos e abas das fichas

Preenchido pelo modelo `@/skills/series/templates/prompt-design.md`. Cole o bloco abaixo como a primeira mensagem de uma sessão nova, aberta na branch `feat/inventory-groups` (com o acordo já enviado ao `origin`). Título sugerido: `Inventory: design dos grupos no Figma`. Tags: `["inventory", "design"]`.

```text
Você é a sessão de DESIGN da série "Grupos de insumos" do RistoApp (módulos `inventory` e `tech-spec`). Contexto renovado: leia tudo do zero. A tarefa foi autorizada pelo usuário; você foi criada pela sessão coordenadora (`session_01K6MDPgm7KEGwu6CkUwAZbZ`). Trabalhe na branch `feat/inventory-groups`.

## 1. Leitura obrigatória
1. `CLAUDE.md` e `.agent/AGENT.md` por inteiro.
2. `.agent/docs/inventory/ACORDO-GRUPOS.md` (decisões, §3 "telas e estados", §4 endpoints, §6 pendências) e `.agent/docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md`.
3. As specs de backend desta série AINDA NÃO EXISTEM (Inventory 46, 47 e Tech-spec 20 vêm depois). Para campos, estados e erros use o §4 do acordo, que é um rascunho.
4. `.agent/specs/components/` (UI-01: tokens, `Base*`, divergências do §9) e `.agent/skills/design/SKILL.md`.
5. `.agent/docs/inventory/figma/LINKS.md`, `.agent/docs/tech-spec/figma/LINKS.md` e o `.agent/docs/inventory/SUMMARY.md` e `.agent/docs/tech-spec/SUMMARY.md` (o que já existe nas telas).
6. O arquivo do Figma: https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp (fileKey `uQ1EIUdvEy6pG1Uu570cXb`). Carregue a skill do plugin do Figma e abra a sessão de arquivo antes de qualquer escrita.

## 2. O que fazer
- Os frames existentes são a BASE: Visão Geral de Estoque (`259-2`) e Visão Geral Fichas Técnicas (`398-1472`). Parta deles e mantenha o padrão visual. As telas finais saem do ACORDO.
- Desenhe SÓ estas telas e estados (acordo §3):
  1. Lista de Grupos (`/estoque/grupos`): carregando, lista, busca, vazia, erro, limite atingido (10/10), grupo de sistema "Produção" (marcado, sem renomear nem excluir) e somente leitura (estoquista e cozinheiro).
  2. Criar e renomear grupo (diálogo) e excluir grupo (confirmação, com e sem insumos).
  3. Detalhe do grupo (`/estoque/grupos/:groupId`): categorias vinculadas, adicionar (criar nova ou vincular existente), desvincular, limite 15/15, categoria em uso, grupo Produção e somente leitura. É onde a categoria é criada, por isso entra no escopo; se achar que sobra, diga na rodada.
  4. Visão Geral de Estoque com o filtro de grupos: o filtro MUDA OS VALORES DOS CARDS (valor em estoque, insumos ativos, abaixo do mínimo e categorias ativas). O usuário quer encontrar o design ideal para o cliente: proponha 2 ou 3 formatos do filtro (seleção múltipla, seleção única, chips) e mostre como os cards comunicam que estão filtrados. Inclua "Todos os grupos", a coluna "Grupo", o filtro de categoria dependente dos grupos escolhidos e o vazio com filtro.
  5. Fichas Técnicas com a separação estrita dos grupos: abas "Pratos" e "Produção" entre o header e a tabela, o filtro de categoria só do grupo da aba, vazio por aba. Proponha se os cards do painel seguem a aba ativa.
- Textos: use os do acordo e proponha os que faltarem, listando-os para o usuário aprovar na rodada. O texto "Semi-preparado" não existe mais: o grupo de sistema se chama "Produção". Dados de exemplo sempre fictícios.
- Os padrões do sistema valem sobre o desenho: tokens e componentes `Base*` da UI-01. Sem dark mode e sem variação que o acordo não pediu.
- NÃO desenhe: cadastro e edição do insumo, importações, formulário de ficha, tela "Categorias de Ficha". Ficam sem frame (descritos no acordo §3).

## 3. Rodadas
- Rodada 1: telas 1, 2 e 3 (grupos). Rodada 2: tela 4 (filtro e cards, com as alternativas). Rodada 3: tela 5 (abas das fichas). Rodada 4: estados que faltarem.
- Ao fim de cada rodada, liste os frames (nome e `node-id`) e as perguntas, e ESPERE o usuário.
- Ajuste só o que o usuário pediu. O design só está pronto com a aprovação explícita dele.

## 4. Entregas
- Frames nomeados conforme as telas do acordo.
- `.agent/docs/inventory/figma/LINKS.md` (telas de estoque) e `.agent/docs/tech-spec/figma/LINKS.md` (abas das fichas), com cada frame e `node-id`.
- A lista do que ficou SEM frame.
- As decisões de desenho que o acordo deixou em aberto (§6): formato do filtro, recorte nos cards, detalhe do grupo no escopo, cards das fichas por aba. Registre-as para a coordenadora levar ao acordo.

## 5. Limites
- Não edite spec nem código. Não apague frame sem pedido do usuário.
- Commit e push só nos arquivos `LINKS.md` e docs do design, na branch `feat/inventory-groups`, e só se o usuário disser "commita e sobe". Nunca PR.
- Pare e pergunte se o desenho exigir mudar comportamento ou texto do acordo.
```
