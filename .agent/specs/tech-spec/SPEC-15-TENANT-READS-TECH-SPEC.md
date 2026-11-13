# Tech-spec 15 — Leitura de fichas pelo contrato de tenant

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI; código em `modules/recipes`) |
| Dependências | CORE-02 |
| Bloqueia     | Operational 03 |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 9, 29, 35; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

## 1. Objetivo

Permitir que o aparelho leia fichas técnicas e as categorias de ficha sem usuário. As leituras usadas pelo aparelho passam a tipar `TenantContext` e são exportadas no `recipes/public.py`.

## 2. Escopo

**Dentro do escopo**
- Tipagem `TenantContext` na lista de fichas, no detalhe da ficha e nas opções de categoria.
- Exportação no `public.py`.

**Fora do escopo**
- Escrita de fichas: o aparelho só lê (decisão 35).
- Rotas do aparelho: Operational 03.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/recipes/services/listing.py`, `recipes.py`, `categories.py` | alterar | Leituras com `TenantContext` |
| `backend/src/modules/recipes/public.py` | alterar | Exportar as leituras |
| `backend/tests/modules/recipes/test_recipes_tenant_reads.py` | criar | Testes desta spec |

## 6. Especificação técnica

- Os valores em R$ que o `cook` não vê continuam filtrados pelo `role` do contexto, como hoje.
- Leitura que use `user_id` fica fora; a divergência é registrada.

## 9. Critérios de aceite

- [ ] Lista, detalhe e opções de categoria aceitam um contexto só com `company_id` e `role`.
- [ ] Com `role = cook`, os valores escondidos do cozinheiro continuam escondidos.
- [ ] A suíte atual de `recipes` passa sem mudança de teste.

## 10. Casos de teste

1. Lista de fichas com contexto mínimo de cozinheiro igual à de um `SecurityContext` de cozinheiro.
2. Detalhe da ficha idem, sem os valores escondidos.
3. Opções de categoria com contexto mínimo.
4. Ficha de outra empresa não aparece.
