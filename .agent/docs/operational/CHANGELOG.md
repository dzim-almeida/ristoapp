# CHANGELOG — `operational`

## 2026-11-13 — Série reorganizada por módulo e telas que faltavam

- **Specs por módulo:** as mudanças em outros módulos saíram das specs do `operational` para specs dos próprios módulos (skill `spec` §2.4):
  - CORE-02 e Auth 17;
  - Transactions 15, Inventory 22, Tech-spec 15 e 16;
  - Production 17, 18 e 19;
  - UI 11 a 13 e NAV-02.
- **Roteiro:** um único roteiro ordena as 21 specs. O `operational` fica com as specs 01 a 08. As antigas 09 e 10 viraram UI 12 e Production 19.
- **Frontend:** as telas de produção e de fichas do aparelho ficam em `features/production` e `features/recipes`, porque uma feature não importa componentes de outra. Decidido com o usuário.
- **Previews:** telas 26 (lotes no aparelho), 27 (lista de cozinheiros vazia) e 28 (cadastro do dispositivo).

## 2026-11-13 — Revisão 1 do acordo, specs reorganizadas e previews corrigidos

- **Acordo:** revisão 1, a partir da verificação em lote com o usuário. Mudanças principais:
  - Cozinheiro declarado nas gravações sem PIN (decisão 50).
  - Contador de PIN em sessão própria e bloqueio progressivo.
  - Pareamento com limite por IP e token em cookie HttpOnly.
  - Rotas próprias em `/api/v1/operational`, com o app web intacto.
  - `TenantContext` no `core`.
  - "Responsável" da OP derivado de `created_by` e `closed_by`, sem tabela de histórico.
  - Perda de vencidos por lote.
  - Cadastro com nome e "novo código" no admin.
  - Alertas dos últimos 7 dias.
- **Specs:** de 8 para 10.
  - A antiga 03 virou a 03 (leitura) e a 04 (gravações declaradas). A antiga 04 (histórico de responsáveis) saiu.
  - A antiga 08 virou a 08 (casca), a 09 (identificação) e a 10 (ações).
  - Todas trazem nota de revisão.
- **Previews:**
  - Casca do dispositivo nas telas do aparelho, e Meu PIN de cozinheiro.
  - Indicador de etapas em barras.
  - Modo de conservação na conclusão.
  - Pré-seleção de quem abriu, e mocks coerentes.
  - Perda de vencidos por lote.
  - Pareamento sem contador de tentativas.
  - Admin com último uso.
  - Coluna "Responsável".
  - Nova tela de separação com declarado. A tela de histórico de responsáveis saiu.

## 2026-11-12 — Acordo consolidado e previews

- Acordo fechado (versão consolidada), previews em HTML e telas SVG em tamanho de tablet.
