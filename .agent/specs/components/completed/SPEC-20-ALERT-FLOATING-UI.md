# UI 20 — Aviso de conclusão flutuante (`BaseAlert floating`)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`shared/components/BaseAlert` e as telas com aviso de sucesso) |
| Dependências | UI-19 |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19): manter o status de conclusão que aparece rapidamente embaixo, no meio da tela, no lugar do cartão fixo no início das páginas |

> **Revisão 1 (2026-12-30) — [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), achado 6:** `bottom-24` continua sendo o lugar do aviso. Quando a barra de ações (UI 18) chega nele, por ter duas linhas ou por estar no fim da página, o aviso fica 10 px acima dela e a acompanha na rolagem (revisa a D1).

---

## 1. Objetivo

O aviso de conclusão (salvou, cadastrou, confirmou) passa a aparecer num cartão no rodapé da janela, centralizado, que some sozinho, em vez de empurrar a página com um cartão no topo. Os erros continuam no topo (e agora rolam, UI 19).

## 2. Escopo

**Dentro do escopo**
- `BaseAlert` ganha `floating` (cartão `fixed inset-x-4 bottom-24 z-50 mx-auto max-w-md shadow-popover`) e `duration` (6000 ms).
- Some sozinho (`v-show`) e volta, contando de novo, quando o texto muda.
- As oito telas de Compras e Estoque (Grupos), Fichas (Categorias) que montavam o cartão à mão usam `floating`.
- Os avisos de sucesso de página de Equipe, Fichas, Movimentações, Meu PIN, Estoque, Produção, Contagem e Vendas usam `floating` (`:floating="tone === 'success'"` onde o tom é dinâmico).

**Fora do escopo**
- Erros, avisos (`warning`) e informativos: ficam no topo.
- Avisos de sucesso que são estado e não evento ("Nenhuma divergência", "Gravado no nome de ...", dicas de e-mail e colunas) e os de diálogo.
- Pilha de vários avisos: o último substitui o anterior.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseAlert/BaseAlert.vue` | alterar | Props `floating` e `duration`; `v-show`, temporizador e classes |
| `frontend/src/shared/components/BaseAlert/BaseAlert.test.ts` | alterar | Casos 18 a 22 |
| `29 telas e componentes de `purchasing`, `inventory`, `recipes`, `team`, `movements`, `operational`, `production`, `stock-count` e `sales`` | alterar | Passam `floating` ao aviso de sucesso; cópias do cartão fixo à mão removidas |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | `bottom-24`, acima da barra de ações (UI 18) | A barra gruda a 16 px do fundo; o aviso não a cobre |
| D2 | O dono do estado não muda | Os temporizadores `NOTICE_MS` dos composables continuam; o cartão também se esconde pelo `duration` |
| D3 | `v-show`, não `v-if` | O texto continua no DOM para detectar a mudança e reabrir |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Posição e `role="status"`.
02. Some depois do `duration`, e a atualização não o traz de volta.
03. Texto novo o traz de volta e conta o tempo de novo.
04. Sem `floating` nunca some nem fica `fixed`.
05. `danger` flutuante não rola.
