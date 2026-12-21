# Roteiro de implementação — Produção, parte 3 (lotes, validade e etiquetas)

_Criado em 2026-11-04, ao fechar os lotes de discussão do [acordo da parte 3](../../docs/production/ACORDO-LOTES.md) (decisões 39 a 88). As 15 specs foram escritas de uma vez em 2026-11-04 (decisão 92) e aprovadas em 2026-11-05 (decisão 93); a ordem de implementação abaixo não muda. O roteiro das partes 1 e 2 está em [`ROTEIRO-IMPLEMENTACAO.md`](./ROTEIRO-IMPLEMENTACAO.md)._

Este roteiro diz **em que ordem** implementar as specs da série, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A série atravessa `inventory`, `transactions` (código no `inventory` e na feature `movements`), `tech-spec` (código em `recipes`), `components` (série UI) e `production`; a coluna "Módulo" da §3 é a que a skill `doc` usa no passo 1. O código de lotes, separação e etiquetas fica no `inventory` (decisão 81).
3. **Uma spec ativa por vez.** Ao retomar numa sessão nova, abra este arquivo e siga do primeiro passo que não está em `completed/`.
4. **Branch:** `feat/production`. Antes do passo 1, trazer a `develop` **por merge** (rebase proibido, `AGENT.md` §6.3). Um commit por spec concluída e **um PR novo** para a `develop` no fim; o [#22](https://github.com/dzim-almeida/ristoapp/pull/22) das partes 1 e 2 já foi mergeado (decisão 87).
5. **Specs** escritas de uma vez (decisão 92): lote de revisão 1 = passos 1 a 4; lote 2 = passos 5 a 7; lote 3 = passos 8 a 15.

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/production/ACORDO-LOTES.md`](../../docs/production/ACORDO-LOTES.md) | Decisões 39 a 88, endpoints (§4) e mapeamento (§5) |
| [`@/docs/production/ACORDO-LOTES.md`, Anexo B](../../docs/production/ACORDO-LOTES.md#anexo-b-previews-das-telas-sem-frame-2026-11-04) | Telas sem frame validadas (V1 a V8); referência de layout, traduzida para os componentes do sistema. Os SVGs dos previews foram removidos em 2026-12-21 |
| [`@/docs/production/figma/LINKS.md`](../../docs/production/figma/LINKS.md) | Frames `533-2`, `535-2`, `536-2` e `537-2`, com os ajustes da decisão 85 |
| [`@/docs/production/ACORDO.md`](../../docs/production/ACORDO.md) | Decisões 1 a 38 (reserva, OP, livro-razão); decisão 5 revisada pela 62 |
| [`@/docs/inventory/SUMMARY.md`](../../docs/inventory/SUMMARY.md) e [`@/docs/transactions/SUMMARY.md`](../../docs/transactions/SUMMARY.md) | `ledger.append`, `lock_item`, reservas, contrato do `public.py` |
| [`@/docs/tech-spec/SUMMARY.md`](../../docs/tech-spec/SUMMARY.md) | Sub-receita, insumo semi-preparado e ficha para a OP |

## 2. Visão geral

```mermaid
flowchart LR
  I16["1. Inventory 16<br/>modos"] --> TS10["2. Tech-spec 10<br/>validade na ficha"]
  I16 --> I17["3. Inventory 17<br/>lotes e alocações"]
  I17 --> I18["4. Inventory 18<br/>separação"]
  I18 --> T13["5. Transactions 13<br/>lote nas movimentações"]
  TS10 & I18 --> P07["6. Production 07<br/>OP com lote"]
  I18 & P07 --> I19["7. Inventory 19<br/>etiquetas"]
  UI08["8. UI 08<br/>leitor de QR"]
  UI09["9. UI 09<br/>etiqueta"]
  TS10 --> TS11["10. Tech-spec 11<br/>modos e validade (tela)"]
  I19 & UI09 --> P08["11. Production 08<br/>lotes (tela)"]
  I18 & UI08 & P08 --> P09["12. Production 09<br/>separação (tela)"]
  P07 & P09 --> P10["13. Production 10<br/>conclusão (tela)"]
  I17 & P08 --> I20["14. Inventory 20<br/>lotes no insumo (tela)"]
  T13 & UI08 --> T14["15. Transactions 14<br/>Saída com lote (tela)"]
```

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | Inventory 16 — modos de conservação | `inventory` | Backend | Inventory 14 | `tdd`, `migration` |
| 2 | Tech-spec 10 — validade na ficha | `tech-spec` | Backend | Inventory 16, Tech-spec 09 | `tdd`, `migration` |
| 3 | Inventory 17 — lotes, porções e alocações | `inventory` | Backend | Inventory 16 | `tdd`, `migration` |
| 4 | Inventory 18 — separação e devolução | `inventory` | Backend | Inventory 17 | `tdd`, `migration` |
| 5 | Transactions 13 — lote nas movimentações | `transactions` | Backend | Inventory 18 | `tdd` |
| 6 | Production 07 — OP com validade e lote | `production` | Backend | Tech-spec 10, Inventory 18 | `tdd`, `migration` |
| 7 | Inventory 19 — etiquetas e histórico do lote | `inventory` | Backend | Inventory 18, Production 07 | `tdd`, `migration` |
| 8 | UI 08 — leitor de QR e campo de código | `components` | Frontend | — | `tdd`, `design` |
| 9 | UI 09 — etiqueta e impressão | `components` | Frontend | — | `tdd`, `design` |
| 10 | Tech-spec 11 — modos e bloco "Validade" | `tech-spec` | Frontend | Tech-spec 10 | `tdd`, `design` |
| 11 | Production 08 — abas, Lotes e Validade, detalhe do lote | `production` | Frontend | Inventory 19, UI 09, Production 07 | `tdd`, `design` |
| 12 | Production 09 — Separação | `production` | Frontend | Inventory 18, UI 08, Production 08 | `tdd`, `design` |
| 13 | Production 10 — conclusão, etiquetas, OP e Nova Produção | `production` | Frontend | Production 07, Production 09 | `tdd`, `design` |
| 14 | Inventory 20 — lotes no insumo e "Ver lotes" | `inventory` | Frontend | Inventory 17, Production 08 | `tdd`, `design` |
| 15 | Transactions 14 — Saída com lote | `transactions` | Frontend | Transactions 13, UI 08 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela terminam também com a skill `verify` no fluxo da própria tela.

### 3.1. Inventory 16 — modos de conservação (backend)

- Mesmo desenho das categorias (`/categories`, sugeridas idempotentes, `*_IN_USE`, `*_LIMIT_REACHED`). Sugeridos: Refrigerado (até 4 °C, teto 5 dias), Congelado (−18 °C ou menos, sem teto), Quente (acima de 60 °C, teto 6 horas) (decisão 52).
- Prazo e teto guardados numa unidade só (horas), exibidos em horas ou dias.
- **Perguntar antes de escrever:** P50 (teto abaixo do prazo de fichas que já usam o modo). Lembrar a P24 (tetos confirmados pelo responsável técnico).
- **Pronto quando:** os casos da spec passam, `alembic check` limpo e a suíte completa do backend está verde.

### 3.2. Tech-spec 10 — validade na ficha (backend)

- `shelf_lives` só na sub-receita; obrigatório em sub-receita nova ou editada; ficha existente sem modo fica com `has_shelf_life = false` (decisão 56).
- Conferir os testes atuais de criação e edição de sub-receita: todos passam a mandar `shelf_lives` (listar na §8 da spec).
- **Pronto quando:** os casos passam, inclusive o teto do modo, e o `recipes/public.py` entrega os prazos.

### 3.3. Inventory 17 — lotes, porções e alocações (backend)

- O maior passo do backend: lotes com saldo gravado, porções, alocações somente-inserção (decisões 44, 47, 50, 51), "Sem lote" derivado, ordem automática (66), situações calculadas na leitura (58), vencido fora do livre (70), "Descartar lote" (69), estorno pelas alocações (71).
- Índices da decisão 50; as duas invariantes (saldo do lote = soma das alocações; soma das alocações = quantidade do lançamento) viram testes.
- Concorrência: a alocação acontece com o insumo travado, na mesma transação do `ledger.append`; um caso com `committed_company` prova duas Saídas simultâneas.
- **Pronto quando:** os casos passam, `alembic check` limpo, a suíte completa do backend está verde e as consultas usam os índices da medição (anexo A).

### 3.4. Inventory 18 — separação e devolução (backend)

- Separado e guardado por lote e por porção; cada leitura já separa (V1); devolução com sobra e "Etiqueta pendente" (decisão 80); perda por validade restrita (64); movimentações manuais só no guardado e o livre da decisão 62.
- O cozinheiro ganha escrita aqui (separar, devolver, perda de separado vencido): testes de papel para cada rota.
- Revisões a aplicar: Inventory 14 (saldo livre) e decisão 5 do acordo 1–2 (já anotada).
- **Pronto quando:** os casos passam, incluindo a leitura simultânea da mesma porção por duas pessoas.

### 3.5. Transactions 13 — lote nas movimentações (backend)

- Lote opcional na Saída e no Ajuste positivo; `MovementOut` com os lotes tocados. O rótulo "Consumo em OP" é só de tela (decisão 72).
- **Pronto quando:** os casos passam e os testes existentes de movimentação continuam verdes sem mudar o contrato publicado.

### 3.6. Production 07 — OP com validade e lote (backend)

- Abertura copia os prazos e recusa ficha sem validade; OPs pendentes da virada copiam na conclusão (decisão 57).
- Conclusão: modo, porcionamento, menor prazo (54), separado obrigatório (59), lote criado pelo `inventory/public.py` na mesma transação; perda culposa pelo separado primeiro (73).
- Lista: situação da separação na OP pendente (V6).
- **Pronto quando:** os casos passam, inclusive duas OPs disputando o mesmo separado, e a suíte completa do backend está verde.

### 3.7. Inventory 19 — etiquetas e histórico do lote (backend)

- Dados da etiqueta (decisão 74), registro de impressão e bloqueios (77), link do QR com o id do lote (79), histórico do lote.
- **Perguntar antes de escrever:** P51 (nome fantasia da empresa pelo `auth/public.py`).
- **Pronto quando:** os casos passam; imprimir a sobra muda a porção de "Etiqueta pendente" para "Guardada".

### 3.8. UI 08 — leitor de QR e campo de código (frontend)

- Componente base em `shared/` (série UI): câmera com leitura contínua, recusa com motivo, campo de código com prefixo do ano atual editável (decisão 60).
- Bibliotecas da decisão 78: conferir versão, licença e manutenção na spec; **instalar só com a confirmação do usuário** (`AGENT.md` §6.2).
- Câmera não funciona no container: o critério fica "não verificado" aqui e vai para o teste do usuário no tablet.
- **Pronto quando:** os casos passam com a câmera simulada, e a story não tem violações do axe.

### 3.9. UI 09 — etiqueta e impressão (frontend)

- Etiqueta 60×40 mm (decisões 74 e 75), folha de impressão do navegador (`@page`), prévia com cartões por etiqueta (frame `537-2`), geração do QR.
- **Pronto quando:** os casos passam e a impressão para PDF no Chromium sai em 60×40 mm, uma etiqueta por página.

### 3.10. Tech-spec 11 — modos e bloco "Validade" (frontend)

- Página "Modos de conservação" em Fichas Técnicas, só admin (decisão 83); bloco "Validade" no formulário da sub-receita; selo "Sem validade" na lista (previews; sem ícones nem citação da RDC, V8).
- **Pronto quando:** os casos passam e a story do formulário continua sem violações do axe.

### 3.11. Production 08 — abas, Lotes e Validade e detalhe do lote (frontend)

- Abas da decisão 82; frames `533-2` e `535-2` com os ajustes da decisão 85; alertas na Visão Geral; rota `/l/:lotId`.
- **Pronto quando:** os casos passam e o link do QR abre o lote depois do login (skill `verify`).

### 3.12. Production 09 — Separação (frontend)

- Página, modal "Separar insumo" e devolução com a etiqueta da sobra (previews do grupo 1, V1 e V2).
- **Pronto quando:** os casos passam e o fluxo separar → devolver em parte → imprimir a sobra funciona no navegador.

### 3.13. Production 10 — conclusão, etiquetas, OP e Nova Produção (frontend)

- Frame `536-2` com a cobertura do separado (V3), prévia `537-2`, detalhe da OP com a leitura, Nova Produção com "Separado" e ficha sem validade (V4, V5), selo na lista (V6).
- **Pronto quando:** os casos passam e a verificação final da §4 está feita.

### 3.14. Inventory 20 — lotes no insumo e "Ver lotes" (frontend)

- Bloco "Lotes" no detalhe do insumo semi-preparado; botão "Ver lotes" na Visão Geral do estoque em "Semi-preparado", sem mudar a lista (decisão 88, V7).
- **Pronto quando:** os casos passam e a variante com lotes da story não tem violações do axe.

### 3.15. Transactions 14 — Saída com lote (frontend)

- Campo "Lote" opcional com o leitor da UI 08; aviso de "vence antes"; mensagens de `SEPARATED_STOCK_LOCKED` e `EXPIRED_STOCK_ONLY`; rótulo "Consumo em OP".
- **Pronto quando:** os casos passam e as stories de Movimentações continuam sem violações do axe.

## 4. Verificação final ponta a ponta

Executada com a skill `verify` ao fim da série, com uma conta de cada papel. Câmera e impressora ficam "não verificado" no container (decisão 87) e são testadas pelo usuário no tablet.

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin insere os modos sugeridos e cadastra a validade de uma sub-receita; tenta prazo acima do teto | Três modos com os tetos; prazo acima do teto recusado |
| V2 | Cozinheiro tenta abrir OP de ficha sem validade | Ficha bloqueada na busca; a API recusa |
| V3 | Cozinheiro abre OP que usa um semi-preparado e tenta concluir sem separar | "Concluir" desabilitado com o motivo; a API recusa com o que falta |
| V4 | Cozinheiro separa pelo código digitado (prefixo do ano) e conclui com porcionamento | Lote criado com o código da OP, validade pelo menor prazo, N porções + restante; prévia das etiquetas |
| V5 | Duas pessoas leem a mesma porção | A segunda leitura é recusada (porção já separada) |
| V6 | Devolver uma porção usada em parte | Sobra com "Etiqueta pendente"; QR antigo recusado; depois de imprimir, a sobra volta a poder ser separada |
| V7 | Estoquista tenta Saída e Ajuste acima do guardado | Recusados com a mensagem da Separação; Saída com lote informado tira daquele lote e avisa o que vence antes |
| V8 | Lote vence com saldo guardado e separado | Bloqueado para separar, para Saída e para as OPs; "Descartar lote" lança a Perda "Validade vencida"; reimpressão recusada |
| V9 | Admin estorna uma Saída que tocou dois lotes | Quantidade volta aos mesmos lotes, no guardado |
| V10 | Visão Geral e estoque | Alertas "Vencem em 24 h" e "Vencidos com saldo"; selo de separação na OP pendente; "Ver lotes" no estoque de semi-preparados |
| V11 | Saldo da virada | Saldo antigo aparece como "Sem lote"; separável sem QR; o lote gerado leva "Origem sem lote" |
| V12 | Isolamento de tenant | Lotes, separações, modos e o link do QR de outra empresa invisíveis e inacessíveis (404) |
