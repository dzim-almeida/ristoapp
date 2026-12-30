# Roteiro de implementação — Importação de pratos e produções

_Criado em 2026-12-30. As sete specs foram aprovadas pelo usuário em 2026-12-30. **A implementação só começa com a ordem dele.**_

Ordem, dependências e conferência da série do [acordo da importação](../../docs/tech-spec/ACORDO-IMPORTACAO.md). O que fazer está nas specs. Caminhos com `@/` são relativos a `.agent/`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` em cada spec. Uma spec ativa por vez. Ao retomar, a próxima é a primeira linha da §3 que não está em `completed/`.
2. **Branch:** `feat/recipes-import-remodel`, já criada a partir da `develop`. Um commit por spec concluída e um PR único para a `develop`, só quando o usuário pedir.
3. **Leitura antes do passo 1:** o acordo inteiro, o [modelo da planilha](../../docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md) e as sete specs.
4. **Entre os passos 2 e 6 a importação da tela não funciona:** o contrato muda antes da tela. Por isso nada vai para a `develop` antes do passo 6.
5. **Numeração:** a branch `feat/dashboard` já usa Inventory 66 e 67 e Tech-spec 24, e também altera `inventory/public.py`, `recipes/public.py` e os índices de specs. Se ela entrar na `develop` antes, faça o merge da `develop` aqui e rode as duas suítes.

## 2. Visão geral

```mermaid
flowchart LR
  I68["1. Inventory 68<br/>limites e catálogos"] --> T25["2. Tech-spec 25<br/>modelo Excel"]
  T25 --> T26["3. Tech-spec 26<br/>prévia"]
  T26 --> T27["4. Tech-spec 27<br/>confirmação"]
  T26 --> T28["5. Tech-spec 28<br/>prato com mais de 1 porção"]
  T27 --> T29["6. Tech-spec 29<br/>tela da importação"]
  T28 --> T30["7. Tech-spec 30<br/>aviso na ficha"]
```

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Inventory 68](../inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md) | `inventory` | Backend | — | `tdd`, `environment` |
| 2 | [Tech-spec 25](./completed/SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md) | `tech-spec` | Backend | 1 | `tdd` |
| 3 | [Tech-spec 26](./completed/SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) | `tech-spec` | Backend | 1, 2 | `tdd` |
| 4 | [Tech-spec 27](./completed/SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) | `tech-spec` | Backend | 1, 3 | `tdd` |
| 5 | [Tech-spec 28](./completed/SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md) | `tech-spec` | Backend | 3 | `tdd` |
| 6 | [Tech-spec 29](./completed/SPEC-29-FRONT-IMPORT-TECH-SPEC.md) | `tech-spec` | Frontend | 3, 4 | `tdd`, `design`, `verify` |
| 7 | [Tech-spec 30](./completed/SPEC-30-FRONT-SINGLE-DISH-TECH-SPEC.md) | `tech-spec` | Frontend | 5 | `tdd`, `design`, `verify` |

Todas terminam com a skill `code-review`, no formato da §3 dela, antes do commit. Nenhuma tem migração nem dependência nova: se aparecer necessidade, é divergência, pare e pergunte.

**Uma ou duas sessões:** a ordem acima serve para uma sessão. Com duas (skill `series`), o frontend espera quase tudo do backend: o passo 6 precisa do 3 e do 4, e o 7 precisa do 5. O ganho é pequeno; a recomendação é uma sessão só, em sequência.

### 3.1. Inventory 68

Mexe no contrato público: os três nomes entram no `public.py`, no `tests/test_architecture.py` e na regra `backend-architecture`. **Pronto quando:** os 10 casos passam.

### 3.2. Tech-spec 25

Copie textos, fórmulas e larguras do modelo; não reescreva. Atenção ao texto que começa com `=` (§6.3) e aos intervalos calculados (§6.4). Ao terminar, mande ao usuário um arquivo gerado, com dados fictícios, para abrir no Excel: um defeito de estrutura achado aqui custa menos que depois da prévia. **Pronto quando:** os 12 casos passam e o LibreOffice recalcula sem erro. A resposta do Excel pode chegar depois, mas antes do PR.

### 3.3. Tech-spec 26

A maior da série. Ordem sugerida: `read_workbook`, valores, leitura por chave, plano sem dependências, dependências, rota. Os textos do §6.10 são finais. Só no fim apague o formato em blocos e o `test_recipe_import.py`, que o agente não criou: a aprovação da spec vale como confirmação. **Pronto quando:** os 49 casos passam e o tempo com 200 fichas está anotado no acordo §6.

### 3.4. Tech-spec 27

Comece pela separação de `write_recipe`, com os testes de cadastro existentes passando sem alteração, e só depois escreva `confirm`. As travas vêm antes de qualquer leitura. O caso 14 (duas confirmações) só vale com commits reais. **Pare e pergunte** se 200 fichas passarem de 3.000 consultas ou de 15 s: o limite da decisão 33 é do usuário. **Pronto quando:** os 18 casos passam e os números estão no acordo §6.

### 3.5. Tech-spec 28

Ler a Revisão 1. O rendimento vai para 1 `un` nos dois modos; o caso 6 prova isso pelo consumo esperado das vendas. **Pronto quando:** os 13 casos passam. **Suíte completa do backend** depois deste passo.

### 3.6. Tech-spec 29

Leia os frames 01 a 07 pelo Figma MCP e os aprendizados de `sr-only` em tabela rolável e de `ApiError` com mock. A seleção (`import-selection.ts`) vem antes da tela. Não use fixture inventada: copie uma resposta real da API da prévia. **Pronto quando:** os 40 casos passam e a tela confere em 390, 768, 1024 e 1280 px.

### 3.7. Tech-spec 30

O texto do `components.test.ts:730` muda junto com o do rendimento antigo. **Pronto quando:** os 13 casos passam. **Vitest completo, lint e tipos** depois deste passo.

## 4. Verificação final ponta a ponta

Com a skill `verify`, pilha local e dados fictícios. Só depois do passo 7.

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Baixar o modelo como admin e como estoquista | As listas têm os cadastros ativos; o cozinheiro não acessa a tela |
| V2 | Enviar 2 produções (uma usa a outra) e 3 pratos, um deles rendendo 8 | Tudo pronto e marcado; o prato mostra os valores divididos |
| V3 | Enviar com insumo que falta, cadastrar em outra aba e "Conferir de novo" | A ficha fica pronta sem reenviar o arquivo; o que foi desmarcado continua assim |
| V4 | Desmarcar uma produção usada por pratos e "Marcar de novo" | Aviso com os nomes; a seleção volta |
| V5 | Inativar um insumo entre a prévia e a confirmação | "Os cadastros mudaram desde a conferência"; nada gravado |
| V6 | Confirmar V2 | Resultado com os totais e as pendências; fichas, insumos produzidos sem saldo e "limites pendentes" no Estoque |
| V7 | Corrigir a planilha e reenviar | As que entraram aparecem como já cadastradas; as corrigidas entram |
| V8 | Enviar o modelo antigo, um CSV e uma planilha vazia | Cada mensagem do frame 07 |
| V9 | Linha de Ingredientes com nome de ficha errado | Aviso "não entram em nenhuma ficha", na prévia e no diálogo |
| V10 | Importar 200 fichas | Termina dentro dos tempos da tela (60 s e 120 s) |
| V11 | Prato gravado com 4 porções: dividir um e manter outro | Valores iguais aos do diálogo; o aviso some; uma venda nova gera o consumo de 1 prato |
| V12 | Os fluxos V2 e V11 em 390 px | Cartões completos, sem rolar para o lado |

O prato de 4 porções do V11 é criado pela API: o formulário não mostra porções. Para uma queda de conexão ao cadastrar, basta o teste automático (Tech-spec 29, caso 34).

## 5. Fechamento

- [x] As duas suítes completas verdes uma vez, depois da última mudança.
- [x] Arquivo gerado aberto no Excel pelo usuário, ou registrado como "não verificado": enviado em 2026-12-30, **não verificado** até a resposta do usuário.
- [x] Tempos com 200 fichas no acordo §6.
- [x] Specs em `completed/`, índices e links corrigidos; notas de revisão aplicadas nas Tech-spec 03, 13, 14, 17, 20 e 21.
- [x] `SUMMARY.md` do `tech-spec`: a seção "Importação de pratos finais" está desatualizada e é reescrita. `CHANGELOG.md` do `tech-spec` e do `inventory`.
- [x] Tabela do `AGENT.md` §1 e `CODEMAP.md` com os números novos.
- [x] `python3 .agent/tools/check_harness.py` sem achados.
- [ ] Perguntar ao usuário antes de abrir o PR.
