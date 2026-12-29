# Production 24 — Lotes esgotados fora da tabela por padrão

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-10) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 44, Production 14 |
| Bloqueia     | — |
| Referência   | [ADR-002](../../../docs/inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md) §2.6 |

## 1. Objetivo

Em "Lotes e Validade", lote esgotado só aparece com filtro ou busca.

## 2. Escopo

**Dentro do escopo:** `toLotsParams` manda `exclude_depleted=true` quando a tela não tem busca, situação nem categoria.

**Fora do escopo:** o bloco "Lotes" do detalhe do insumo (já tem "Mostrar esgotados"); aviso na tela de que esgotados estão ocultos (o filtro "Esgotado" os mostra).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/service.ts` | alterar | regra acima em `toLotsParams` |
| `frontend/src/features/production/service.test.ts` | alterar | casos da §5 |

## 4. Decisões desta spec

1. **"Filtro" inclui a categoria**: com a categoria escolhida, os esgotados aparecem (a regra é "só sem nada filtrado ou buscado").
2. **Sem chave na URL**: a regra vem dos filtros que já estão na URL; limpar os filtros volta a esconder os esgotados.

## 5. Casos de teste (`service.test.ts`)

1. Sem filtro nem busca: `exclude_depleted: 'true'`.
2. Com busca, situação (inclusive `depleted`) ou categoria: o parâmetro não vai.

## 6. Critérios de aceite

- [x] Os 2 casos passam e a suíte completa do frontend continua verde.
