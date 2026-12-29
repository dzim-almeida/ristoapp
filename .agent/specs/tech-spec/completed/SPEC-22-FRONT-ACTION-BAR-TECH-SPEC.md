# Tech-spec 22 — Barra de ações no formulário da ficha técnica

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`recipes`) |
| Dependências | UI-18 |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19); Fichas técnicas sem Importar fichas |

---

## 1. Objetivo

`RecipeFormFooter` passa a ser montado sobre a `BaseActionBar`: Cancelar à esquerda e o botão de salvar (rótulo da ficha) à direita, flutuando.

## 2. Escopo

**Dentro do escopo**
- `RecipeFormFooter.vue`.

**Fora do escopo**
- `ImportRecipesView`: fica como está, por decisão do usuário.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/recipes/components/RecipeFormFooter.vue` | alterar | Usa `BaseActionBar`; mesma API |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Mantém o componente `RecipeFormFooter` | Troca só o miolo; a tela e os testes não mudam |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Os testes de `recipes` seguem passando.
