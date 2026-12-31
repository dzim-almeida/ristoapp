# Tech-spec 34 — Nomes novos na planilha de importação (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30), feita na série da importação, sem ler a versão 1 |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | `feat/recipes-import-remodel` na `develop` (Tech-spec 25 a 27): a importação termina com os nomes atuais e esta spec os corrige depois |
| Bloqueia     | Tech-spec 35 (§6.3) |
| Referência   | [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md); [acordo da revisão](../../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md) P2 |

> Os caminhos abaixo existem na branch `feat/recipes-import-remodel`, lida em 2026-12-30 (`3ef0f7a6`). Reconferir depois da integração.

> **Revisão 1 (2026-12-30), decisão do usuário:** a planilha da versão 1 **não é aceita** ([acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisão 41). Ela recebe `IMPORT_TEMPLATE_INVALID`, e a tela oferece o modelo novo. Ficam sem efeito a §6.2, a D1, o segundo critério da §9 e os casos 2, 3 e 6. O resto está nas revisões de nomes das Tech-spec 25 a 27 e 29.

---

## 1. Objetivo

A planilha falar os mesmos nomes da tela, sem recusar a planilha que a pessoa já baixou e preencheu.

## 2. Escopo

**Dentro do escopo:** títulos de abas, colunas, dicas, listas, instruções e mensagens da prévia; leitura das versões 1 e 2.

**Fora do escopo:** regras, limites, chaves da linha 3, campos da resposta (`productions` e `dishes` continuam) e aparência.

## 3. Arquivos afetados

Caminhos em `backend/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `src/modules/recipes/services/import_layout.py` | alterar | Textos (§6.1); `TEMPLATE_VERSION = 2`; `TITLES_V1` |
| `src/modules/recipes/services/import_template.py` | alterar | Nomes de aba nas fórmulas, listas e instruções |
| `src/modules/recipes/services/import_reader.py` | alterar | §6.2 |
| `src/modules/recipes/services/import_plan.py`, `errors.py` | alterar | Mensagens |
| `tests/modules/recipes/test_recipe_import_template.py`, `test_recipe_import_preview.py` | alterar | Textos esperados e §10 |

## 4. Contrato da API

Rotas e formato iguais. Mudam os textos de `sheet`, `field` e `message` na prévia.

## 6. Especificação técnica

### 6.1. Textos

| Hoje | Passa a |
|------|---------|
| Aba "Produções" | "Preparos" |
| Aba "Ingredientes" | "Insumos" |
| "Nome da produção", "Produção" (coluna de Conservação) | "Nome do preparo", "Preparo" |
| "Insumo ou produção" | "Insumo ou preparo" |
| "Preço no cardápio (R$)" | "Preço de venda (R$)" |
| "Embalagem" (coluna de Pratos) | "Recipiente de serviço" |
| "Categorias de Produção", "Insumos e produções (auxiliar)" | "Categorias de Preparos", "Insumos e preparos (auxiliar)" |
| "Falta lançar os ingredientes", "Falta o preço no cardápio" | "Falta lançar os insumos", "Falta o preço de venda" |
| "Importar pratos e produções" | "Importar pratos e preparos" |

Nas dicas, introduções, instruções e mensagens: produção → preparo, com a concordância ("cada preparo é guardado", "um preparo desta planilha"); ingrediente → insumo; "a receita rende" → "a ficha rende"; "da receita inteira" → "da ficha inteira"; "grupo Produção" → "grupo Preparos". A mensagem de insumo que falta passa a "“{nome}” não está no Estoque nem nos preparos deste arquivo." "Embalagem, gás e outros" fica.

### 6.2. Duas versões

```python
TEMPLATE_VERSION = 2
READABLE_VERSIONS = (1, 2)
# Sheet titles of version 1, by the key prefix; the column keys never changed
TITLES_V1 = {"productions": "Produções", "dishes": "Pratos", "lines": "Ingredientes", "shelf_lives": "Conservação", "steps": "Modo de preparo"}
```

O leitor abre `_ristoapp`, lê a versão e só então pede as abas pelos títulos dela. O conteúdo é indexado pela aba do layout atual, e a coluna é achada pela chave da linha 3, como hoje. Os erros citam **o título que está no arquivo**, para a pessoa achar a aba.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Aceitar a versão 1 | A pessoa pode ter baixado e passado dias preenchendo |
| D2 | Aba "Insumos", com a lista de cadastros continuando em "Listas" | São as linhas de insumo de cada ficha; a introdução da aba explica |

## 8. Ajustes em outras specs

Nota de revisão nas Tech-spec 25 e 26 e em `docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md` (chegam com a branch).

## 9. Critérios de aceite

- [x] Nenhum "produção", "ingrediente" ou "cardápio" no arquivo gerado, fora de dado da empresa.
- ~~A mesma planilha nas versões 1 e 2 dá a mesma prévia, fora o nome da aba nos erros.~~ Revisão 1.
- [x] O LibreOffice recalcula o arquivo novo sem erro (fórmulas com o nome novo das abas).
- [x] O usuário abre o arquivo no Excel sem aviso de reparo (confirmado em 2026-12-30).

## 10. Casos de teste

1. Modelo gerado: títulos, listas e versão 2.
2. Arquivo da versão 1, criado no teste com os títulos antigos: prévia igual à do mesmo conteúdo na versão 2.
3. Erro na versão 1 diz "Ingredientes, linha 12"; na versão 2, "Insumos, linha 12".
4. Versão 3 ou ausente: `IMPORT_TEMPLATE_INVALID`.
5. Versão 2 com uma aba renomeada: `IMPORT_TEMPLATE_INVALID`.
6. Confirmar um arquivo da versão 1: grava como hoje.
7. Fórmulas citam `'Preparos'` e `'Insumos'`, nunca as abas antigas.
