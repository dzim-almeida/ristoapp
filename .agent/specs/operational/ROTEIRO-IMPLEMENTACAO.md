# Roteiro de implementação — `operational`

Série de oito specs, em uma branch (`feat/operational-device`), com um commit por spec concluída e um único PR para `develop` no fim (`AGENT.md` §7).

| Passo | Spec | Camada | Depende de | Skills |
|-------|------|--------|------------|--------|
| 1 | Operational 01 | Backend | — | `doc`, `tdd`, `migration` |
| 2 | Operational 02 | Backend | 1 | `doc`, `tdd`, `migration` |
| 3 | Operational 03 | Backend | 1, 2 | `doc`, `tdd` |
| 4 | Operational 04 | Backend | 3 | `doc`, `tdd`, `migration` |
| 5 | Operational 05 | Backend | 4 | `doc`, `tdd` |
| 6 | Operational 06 | Frontend | 1, 2 | `doc`, `tdd`, `design`, `verify` |
| 7 | Operational 07 | Frontend | 2 | `doc`, `tdd`, `design`, `verify` |
| 8 | Operational 08 | Frontend | 3, 5 | `doc`, `tdd`, `design`, `verify` |

**Perguntas antes de implementar a 08:** o armazenamento do token no navegador do dispositivo (acordo, P4) precisa de revisão com a equipe.

**Verificação final ponta a ponta** (skill `verify`), nos quatro tamanhos de referência da README:
1. Admin gera código, o tablet pareia, o token é emitido e o aparelho lista os cozinheiros com PIN na ordem LIFO.
2. Cozinheiro abre pedido sem PIN, conclui com PIN, troca o responsável na hora e o histórico mostra a troca.
3. Cancelamento e perda pedem PIN. Separação e devolução não pedem.
4. Quatro PINs errados seguidos mostram a contagem. O quinto bloqueia o cozinheiro. Vinte erros do dispositivo bloqueiam o aparelho, e o admin recebe o aviso.
5. Revogação do dispositivo impede a próxima ação, sem desfazer as ações anteriores.

**Pronto quando:** os critérios de aceite de cada spec passam, a verificação final é feita e o PR está pronto para revisão.
