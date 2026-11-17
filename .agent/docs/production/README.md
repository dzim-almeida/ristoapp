# 🍳 Produção — RistoApp

Série **Production** (`@/specs/production/`): as ordens de produção da cozinha, com reserva de estoque, conclusão pelo custo real, lotes com validade e etiquetas, e a produção no aparelho compartilhado. Esta pasta se divide em três porque o módulo foi planejado em três momentos.

> Rascunho criado pelo agente (módulo com a documentação em subpastas pede um índice na raiz, ver `@/docs/README.md`). O time pode reescrevê-lo.

## Por onde começar

**`process/` é a pasta principal.** O `README.md`, o `SUMMARY.md`, o `CHANGELOG.md` e os aprendizados (`learn/`) dela cobrem o módulo inteiro, inclusive as partes que vieram depois. As outras duas pastas guardam só o acordo do momento em que foram planejadas.

| Pasta | O que é | Abra quando |
|-------|---------|-------------|
| [`process/`](./process/README.md) | Módulo base: Ordem de Produção (abertura, reserva, conclusão, cancelamento). Traz o [`SUMMARY.md`](./process/SUMMARY.md) (estado atual), o [`CHANGELOG.md`](./process/CHANGELOG.md) e o [`ACORDO.md`](./process/ACORDO.md) | **Sempre**, primeiro: é o estado atual do módulo |
| `batch/` | Parte 3: lotes, validade e etiquetas. Só o [`ACORDO.md`](./batch/ACORDO.md), os materiais anexos (`Escopo_Lotes_e_Validade_onlinenotepad.io.txt` e o PDF da parte 3) e as telas de referência (`figma/`, `previews/`) | Para o motivo de uma decisão de lote, de validade ou de etiqueta (as specs citam as decisões do acordo pelo número) |
| `revisao/` | Revisão de satisfação de estoque, fichas e produções, implementada em 2026-11-10. Só o [`ACORDO.md`](./revisao/ACORDO.md) e o anexo `ESTOQUE_onlinenotepad.io.pdf` | Para o motivo de um ajuste da revisão (decisões `R`) |

## Onde está o código

- Backend: [`backend/src/modules/production/`](../../../backend/src/modules/production/README.md)
- Frontend: [`frontend/src/features/production/`](../../../frontend/src/features/production/README.md), rota `/producao`
- A produção no aparelho compartilhado (`/dispositivo/producao`) é descrita em [`@/docs/operational/`](../operational/README.md)
- Os efeitos no estoque, nas movimentações e nas fichas são specs do `inventory`, do `transactions` e do `tech-spec`
- Mapa completo: [`CODEMAP.md`](../../CODEMAP.md)
- Specs: [`@/specs/production/`](../../specs/production/README.md)
