# Remodelagem da contagem — objetivos de cada spec

_Resumo de 2026-12-21. Detalhe completo em cada spec e no [roteiro](./ROTEIRO-REMODELAGEM.md). Decisões do [acordo](../../docs/stock-count/ACORDO-REMODELAGEM-CONTAGEM.md) entre parênteses._

## O que a série entrega

- Rotinas arquivadas, fora de todas as telas e da API. Os dados ficam.
- Toda contagem nova tem nome obrigatório. Contagens antigas seguem com `CT-NNNN`.
- Cada grupo de insumo da contagem é um cartão, com responsável. Pode ser cozinheiro.
- O cozinheiro entra pelo app, sem PIN, e só vê e mede o próprio cartão, sem valores.
- O admin finaliza a contagem depois que todos os cartões foram enviados. O corte acontece nessa finalização.
- Contagem completa e parcial por grupo de insumo. A parcial também aceita insumos escolhidos.

## Backend

| Passo | Spec | Objetivo | Entrega principal |
|-------|------|----------|-------------------|
| 1 | **49** | Preparar os dados sem mudar quem faz o quê | Nome da contagem, responsável e colunas de envio no cartão, `archived_at` na rotina. Uma migração aditiva |
| 2 | **50** | O responsável do cartão mede, e o cozinheiro entra no módulo | Acesso por cartão na camada de serviço. Respostas do cozinheiro sem valores. Rota de envio do cartão |
| 3 | **51** | Finalização pelo admin, com corte e recontagem por cartão | Finalização só com todos os cartões enviados. Corte gravado nela. Recontagem reatribui o cartão. Reatribuição só do admin |
| 4 | **Inventory 65** | Dar à contagem a leitura dos insumos dos grupos escolhidos | Duas leituras públicas novas. Sem rota nem migração |
| 5 | **52** | Abrir contagem por "Nova Contagem", com um cartão por grupo | Escopos `all`, `item_groups` e `items`. Cada cartão nasce com responsável |
| 6 | **53** | Tirar rotinas e grupos de contagem da produção | Migração de dados arquiva todas as rotinas. Saem as rotas de rotina, agenda e grupos. Código sem uso removido, sem apagar tabela |

## Frontend

| Passo | Spec | Objetivo | Entrega principal |
|-------|------|----------|-------------------|
| 7 | **54** | Visão Geral só de contagens | Sem abas, botões nem telas de rotina ou de grupos. Nome da contagem nas telas |
| 8 | **55** | "Nova Contagem" com nome e cartões | Tela única de abertura. Nome obrigatório. Completa ou parcial. Responsável de cada cartão na prévia |
| 9 | **56** | Progresso por cartão, envio e finalização | Cartão com responsável e estado. "Enviar cartão". "Finalizar contagem" só para o admin, com o corte explicado |
| 10 | **57** | A tela do cozinheiro | "Minhas contagens" com só os cartões dele. Medição cega do próprio cartão. Sem nenhuma outra tela |
| 11 | **58** | Conferência e recontagem por cartão | Conferência agrupada por cartão. Recontagem reatribui os cartões. Textos do corte na finalização |

## Pontos a conferir antes da implementação

1. **Cartão sem responsável (spec 52 × acordo 199).** O acordo diz que a contagem não abre sem responsável em todo cartão. A spec 52 diz que, por padrão, o cartão fica com o responsável da contagem. Qual vale?
2. **Rota de arquivo de rotina (acordo §4 × spec 53).** O acordo ainda lista uma "rota de arquivo". A spec 53 não tem rota, por decisão sua de 2026-12-20. O acordo precisa ser corrigido.
