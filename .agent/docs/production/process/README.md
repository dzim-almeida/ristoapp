# Produção (`production`) — ordens de produção da cozinha

Documento do módulo: resume o plano do time ([documento de visão](./RistoApp%20·%20Módulo%20de%20Produção%20de%20Cozinha%20e%20Ordens%20de%20Produção%20%28OP%29.md), 2026-10-29) com as decisões do [acordo](./ACORDO.md). O documento de visão é a fonte das regras de negócio e o Figma, do layout (acordo, decisão 8); quando o acordo diverge dos dois, vale o acordo. Mudanças neste documento são propostas pelo agente e aprovadas pelo time.

O código fica no módulo `production` (backend `src/modules/production/`, frontend `features/production/`, rota `/producao`). Os impactos no estoque e nas fichas são specs do `inventory`, do `transactions` e do `tech-spec` (acordo, decisão 1).

## 1. O que o módulo entrega

- **Ordem de Produção (OP)** de uma sub-receita ativa, aberta pelo volume desejado: reserva os insumos, sem lançamento no livro-razão.
- **Conclusão** com o rendimento real: baixa dos insumos, entrada do insumo semi-preparado pelo custo real e Δ% de rendimento.
- **Cancelamento** sem uso (só libera a reserva) ou com perda (baixa definitiva como perda culposa, com categoria e justificativa).
- **Visão Geral de Produção**, **Nova Produção** (várias fichas de uma vez, com prévia consolidada) e **detalhe da OP**.
- **Reservado e Livre** no estoque, com a Saída manual barrada acima do livre.

Fora desta fase: lotes, PVPS, validade, etiquetas, PIN, trava de tolerância, OP de Prato Final e custos indiretos (acordo §7).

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
