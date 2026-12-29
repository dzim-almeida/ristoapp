# Contagem sempre com cartões: helpers de teste e o corte da finalização

- **Data:** 2026-12-21
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 51 e 52
- **Tipo:** armadilha

## Contexto

Depois da Stock-Count 51 (finalização só com todos os cartões enviados) e da 52 (toda contagem nasce com cartões), cerca de 140 testes antigos quebraram de uma vez: eles mediam e chamavam `POST /executions/{id}/submit` direto, esperavam `NOT_RESPONSIBLE` onde agora vem `CARD_NOT_YOURS`, comparavam o marco da baixa com o `submitted_at` da rodada e abriam contagem por rotina, categoria ou grupo de contagem.

## Aprendizado

- Finalizar contagem em teste passa por `submit_count` (`conftest.py`): ele envia os cartões que faltam e só então finaliza, e devolve a recusa do cartão (`ITEMS_PENDING`) quando há uma. Chamar `/submit` direto só serve para testar a própria finalização.
- O corte (`execution.cut`) é o da finalização do admin, e não o `submitted_at` da rodada: testes de baixa, estorno e CMV comparam com o `cut`.
- Contagem sem cartão só existe no histórico. `make_execution` não grava itens; para esse caso use `start_count_without_cards` (abre pela API e apaga os cartões no banco).
- A ordem dos cartões é por nome do grupo de insumo, não a ordem em que os ids vieram no corpo.

## Como aplicar

Ao mudar uma regra que vale para toda contagem, procure primeiro os helpers de abertura e de envio do `conftest.py` e mude lá; só depois ajuste os testes que dependem do detalhe.
