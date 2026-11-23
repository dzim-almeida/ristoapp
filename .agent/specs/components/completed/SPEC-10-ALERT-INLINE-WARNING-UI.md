# UI 10 — `BaseAlert`: texto alinhado ao ícone em uma linha e tom de aviso

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-10) — revisão 1 |
| Camada       | Frontend (Vue 3 + TypeScript, `shared/components`) |
| Dependências | UI-01 (`BaseAlert`) |
| Bloqueia     | Production 14 (card âmbar); os avisos de Inventory 21 e Production 13 melhoram sem mudar código |
| Referência   | [acordo da revisão](../../../docs/production/ACORDO-REVISAO.md) decisões R12 e R14 · imagens 9 e 16 |

> **Revisão 1 (2026-11-10) — escopo reduzido ao abrir o código (implementação):** a primeira versão criava `BaseTip`, `BaseCompositionBar` e `MarginScale`. Lendo o código: (a) os "tips" das telas já são o `BaseAlert` neutro com ícone, e o defeito é só o texto de uma linha ficar no topo, desalinhado do ícone; (b) a régua de composição é o `MarginBar.vue` da feature `recipes`, com regra de negócio (faixas de margem), e não cabe em `shared/`: a refatoração para o estilo da imagem 4 fica inteira na Tech-spec 14; (c) o cabeçalho que falta na Visão Geral de Produção é a linha "Módulo de produção" que as outras páginas já escrevem na própria view (Production 11). Arquivo renomeado de `SPEC-10-TIP-RULER-HEADER-UI.md`.

> **Revisão 2 (2026-11-20) — UI 14:** o `BaseAlert` ganha o espaço opcional `actions`: uma ação à direita do texto ("Lançar vendas" do lembrete de saldo desatualizado), que vai para baixo dele abaixo de 640 px (`flex-wrap`). Sem o espaço, o DOM é o de antes.

## 1. Objetivo

1. O texto de um `BaseAlert` neutro com ícone fica centralizado na altura do ícone quando cabe em uma linha, e segue alinhado ao topo quando quebra (R12; imagem 16).
2. O `BaseAlert` ganha o tom `warning` (âmbar), para o aviso dos semi-preparados sem lote (R14).

## 2. Escopo

**Dentro:** `BaseAlert.vue`, o teste e a story. **Fora:** trocar os avisos das telas (não precisam mudar: todos usam o `BaseAlert`); régua de composição (Tech-spec 14); cabeçalho da Produção (Production 11).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseAlert/BaseAlert.vue` | alterar | Tom `warning`; corpo com altura mínima do ícone e centralizado |
| `frontend/src/shared/components/BaseAlert/BaseAlert.test.ts` | alterar | Casos da §6 |
| `frontend/src/shared/components/BaseAlert/BaseAlert.stories.ts` | alterar | Story do tom `warning` e do aviso de uma linha |

## 4. Especificação técnica

- **Uma linha:** no tom neutro com ícone (ladrilho de 32 px), o bloco do texto recebe `flex min-h-8 flex-col justify-center`. Com uma linha, o texto fica no meio do ladrilho; com várias, o bloco cresce e o ladrilho continua no topo. Só CSS, sem medir texto.
- **Tom `warning`:** `rounded-xl border-amber-border bg-amber-soft text-amber`, ícone padrão `TriangleAlert`, anunciado como `status` quando `live`. Usa os tokens âmbar que já existem.

## 5. Critérios de aceite

- [x] Aviso neutro com ícone e uma linha: texto centralizado na altura do ícone.
- [x] Tom `warning` com as classes âmbar e o ícone padrão.
- [x] Testes do `BaseAlert` passam.

## 6. Casos de teste (`BaseAlert.test.ts`)

1. Neutro com ícone: o corpo tem `min-h-8` e `justify-center`.
2. Neutro sem ícone e demais tons: o corpo não tem `min-h-8`.
3. `warning`: classes âmbar, ícone padrão e `role="status"` quando `live`.
