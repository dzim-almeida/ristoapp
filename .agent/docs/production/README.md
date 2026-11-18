# Produção (`production`) — ordens de produção da cozinha

Documento do módulo: resume o plano do time ([documento de visão](./anexos/RistoApp%20·%20Módulo%20de%20Produção%20de%20Cozinha%20e%20Ordens%20de%20Produção%20%28OP%29.md), 2026-10-29) com as decisões do [acordo](./ACORDO.md). O documento de visão é a fonte das regras de negócio e o Figma, do layout (acordo, decisão 8); quando o acordo diverge dos dois, vale o acordo. Mudanças neste documento são propostas pelo agente e aprovadas pelo time.

O código fica no módulo `production` (backend `src/modules/production/`, frontend `features/production/`, rota `/producao`). Os impactos no estoque e nas fichas são specs do `inventory`, do `transactions` e do `tech-spec` (acordo, decisão 1).

## Arquivos desta pasta

O módulo foi planejado em três momentos, e cada um deixou o seu acordo. O estado atual e o histórico cobrem o módulo inteiro.

| Arquivo ou pasta | O que é |
|------------------|---------|
| [`SUMMARY.md`](./SUMMARY.md) | Estado atual do módulo inteiro: ordens, parte 3, revisão e modo dispositivo. **Abra primeiro** |
| [`CHANGELOG.md`](./CHANGELOG.md) | Histórico por spec concluída |
| [`ACORDO.md`](./ACORDO.md) | Decisões do módulo base: ordens de produção |
| [`ACORDO-LOTES.md`](./ACORDO-LOTES.md) | Parte 3: lotes, validade e etiquetas |
| [`ACORDO-REVISAO.md`](./ACORDO-REVISAO.md) | Revisão de satisfação de estoque, fichas e produções, implementada em 2026-11-10 (decisões `R`) |
| [`learn/`](./learn/README.md) | Aprendizados do módulo |
| [`figma/`](./figma/LINKS.md) | SVGs dos frames e os links do Figma |
| [`previews/`](./previews/README.md) | Telas da parte 3 que não têm frame no Figma |
| `anexos/` | Materiais anexos aos acordos: o documento de visão do time, o escopo e o PDF da parte 3 e o PDF da revisão |

As specs citam as decisões pelo número. Cada acordo tem a sua numeração: abra o acordo que a spec indica no cabeçalho.

## Onde está o código

- Backend: [`backend/src/modules/production/`](../../../backend/src/modules/production/README.md)
- Frontend: [`frontend/src/features/production/`](../../../frontend/src/features/production/README.md), rota `/producao`
- A produção no aparelho compartilhado (`/dispositivo/producao`) é descrita em [`@/docs/operational/`](../operational/README.md)
- Mapa completo: [`CODEMAP.md`](../../CODEMAP.md) · specs: [`@/specs/production/`](../../specs/production/README.md)

## 1. O que o módulo entrega

- **Ordem de Produção (OP)** de uma sub-receita ativa, aberta pelo volume desejado: reserva os insumos, sem lançamento no livro-razão.
- **Conclusão** com o rendimento real: baixa dos insumos, entrada do insumo semi-preparado pelo custo real e Δ% de rendimento.
- **Cancelamento** sem uso (só libera a reserva) ou com perda (baixa definitiva como perda culposa, com categoria e justificativa).
- **Visão Geral de Produção**, **Nova Produção** (várias fichas de uma vez, com prévia consolidada) e **detalhe da OP**.
- **Reservado e Livre** no estoque, com a Saída manual barrada acima do livre.

Fora desta fase: lotes, PVPS, validade, etiquetas, PIN, trava de tolerância, OP de Prato Final e custos indiretos (acordo §7). Lotes, PVPS, validade e etiquetas vieram na parte 3 ([`ACORDO-LOTES.md`](./ACORDO-LOTES.md)); o PIN está no módulo [`operational`](../operational/README.md).

## 2. Conceitos

| Termo | O que é |
|-------|---------|
| Estoque Seco | Os insumos brutos (`kind = raw`) |
| Estoque de Produção | Os insumos semi-preparados (`kind = semi_prepared`), um por sub-receita. Mesmo livro-razão do Estoque Seco, separado pelo tipo (decisão 9) |
| Ordem de Produção (OP) | Pedido de produzir um volume de uma sub-receita. Código `OP-AAAA-NNN`. Status Pendente, Concluída ou Cancelada; nunca é editada |
| Reserva | Quantidade de um insumo prometida a uma OP pendente. Vive no `inventory` (decisão 4) |
| Saldo livre | Saldo físico − reservas ativas. A abertura da OP e a Saída manual conferem o livre; Perda e Ajuste não (decisão 5) |
| Custo real da produção | Σ (quantidade baixada × custo médio do insumo) ÷ rendimento real. É o custo da Entrada de produção do semi-preparado (decisão 21) |
| Δ% de rendimento | (rendido − previsto) ÷ previsto × 100. Gravado; abaixo de −20% a OP ganha o selo "Rendimento baixo" (decisão 14) |

## 3. Ciclo de vida

```mermaid
stateDiagram-v2
  [*] --> Pendente: abrir (reserva os insumos)
  Pendente --> Concluída: concluir com o rendimento real (baixa, entrada do semi-preparado, consome a reserva)
  Pendente --> Cancelada: cancelar sem uso (libera a reserva)
  Pendente --> Cancelada: registrar perda (baixa como Perda, consome a reserva)
```

## 4. Dependências entre módulos

`production` → `recipes/public.py` (ficha para a OP, custo teórico) e `inventory/public.py` (reservas, saldo livre, lançamentos). Nem o `inventory` nem o `recipes` importam o `production`; o livro-razão guarda só o código da OP como texto (decisão 24).
