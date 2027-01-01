# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-31: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Stock-Count 62: as vendas voltam ao CMV e ao relatório (backend)
**Módulos afetados:** stock-count (backend), sales e dashboard (documentos). Sem migração e sem mudança de formato na API.
### Alterado
- `SALES_COMPARISON_ENABLED = True`: faturamento, CMV %, "Vendas" na composição e esperado por insumo, ou o motivo de não haver. O CMV em R$ é o mesmo.
- Reverter o commit desta spec desliga a leitura; o Painel continua, na forma "Sem vendas".
### Decisões
- As vendas lançadas pela conta antiga não foram tocadas. Nada a fazer com elas (decisão do usuário, 2026-12-31).

## 2026-12-31 — Stock-Count 72: "Produção" sem o preparo usado em outro preparo (backend)
**Módulos afetados:** stock-count (backend). Sem campo novo.
### Alterado
- No CMV por ciclo e no relatório da contagem, "Produção" não soma mais o preparo usado em outro preparo; o valor vai para "Não explicado". O total do CMV e os valores por insumo não mudam. É o mesmo número do Painel (decisão 23 do Painel, do usuário).

## 2026-12-31 — Stock-Count 74: CMV dos ciclos no contrato público (backend)
**Módulos afetados:** stock-count (backend). Sem rota, sem migração. As telas da Contagem não mudam.
### Adicionado
- `get_cmv_reading`: de cada ciclo completo, os insumos (compras separadas do saldo inicial), o caminho do CMV, o faturamento, as vendas esperadas e o previsto pelas fichas; e o estoque em cada contagem completa. Uma leitura do livro, com o cálculo da tela da Contagem.
### Decisões
- O preparo vendido num prato entra no previsto mesmo com o grupo Preparos fora do CMV: o que ele levou de insumo comprado está no CMV.

## 2026-12-31 — Stock-Count 73: contagens completas no contrato público (backend)
**Módulos afetados:** stock-count (backend). Sem rota, sem migração.
### Adicionado
- `get_closings`, `get_closing_items`, `sales_window`, `open_sales_window`, `sales_comparison_on` e `operational_day` no `public.py`, para o Painel: quais contagens completas existem, quantos insumos faltaram, o grupo de cada insumo na época e os dias de vendas de cada ciclo.
### Decisões
- Os testes que dependem das vendas fixam a chave com `switch_sales` (`cycle_world.py`), para não mudarem quando a Stock-Count 62 a ligar.

## 2026-12-31 — Stock-Count 71: reabrir um grupo enviado
**Módulos afetados:** stock-count (backend, com migração `a7d2c9f4b1e3`, e frontend).
### Adicionado
- "Reabrir grupo" (`POST /stock-count/executions/{id}/cards/{card_id}/reopen`): o responsável do grupo ou o administrador, enquanto a contagem não foi finalizada. Voltam a abrir só os itens fechados pelo último envio; medições, etiquetas lidas e a marca de estoque ficam. Evento "Grupo reaberto" na trilha.
### Alterado
- Os textos que mandavam pedir a recontagem para corrigir um grupo enviado agora falam da reabertura; depois da finalização, continuam falando da recontagem. A mensagem da API para um item já enviado (`ITEM_NOT_EDITABLE`) também mudou.
### Decisões
- Revisa, por pedido do usuário, as decisões 194 e 197 da remodelagem e a linha da ADR-004.

## 2026-12-31 — Stock-Count 70: modo medição no celular
**Módulos afetados:** stock-count (frontend).
### Adicionado
- "Medir um por vez", só no celular e com o grupo editável (estoquista, administrador e cozinheiro): um insumo por vez, teclado numérico na tela, ajuste rápido, unidades e fardos em um toque, soma de quantidades, "Pular" e "Próximo item". No fim: medir os pulados, enviar o grupo, ir ao próximo ou sair. O endereço guarda o modo (`?modo=medicao`).
### Corrigido
- "Medir de novo" do insumo que não é semi-preparado, depois de "O estoque deste insumo mudou durante a medição", falhava sempre. Agora a próxima medição reinicia o insumo.
- Leitura de etiquetas: o peso do pote diz o insumo e o lote (antes, "Porção 1"), o pote lido mostra a unidade do peso, e a instrução da câmera aparece uma vez só (Revisão 4).
### Decisões
- Unidades e fardos ficam todos numa linha que desliza para o lado, sem "Mais" (Revisão 3).
- O botão de entrada fica logo abaixo do título, e "Ler etiquetas" é secundário enquanto ele aparece (Revisão 2).
- O que está sendo digitado só vai ao servidor em "Próximo item", ao voltar, sair ou trocar de app; "Pular" descarta. "Próximo grupo" exige insumo pendente.

## 2026-12-31 — Sales 43: seeds de verificação voltam a rodar
**Módulos afetados:** stock-count (`backend/scripts`, só dados de teste).
### Corrigido
- `seed_count_and_label.py` e `seed_cmv_cycles.py` voltam a terminar num banco limpo: grupos das categorias de ficha, grupos de insumo no lugar dos de contagem, nome e envio por cartão, leitura por QR da estoquista e perda declarada num aparelho da cozinha.

## 2026-12-31 — Stock-Count 69: faturamento a confirmar e nome da cobertura (frontend)
**Módulos afetados:** stock-count (frontend). Só aparece com a leitura das vendas ligada.
### Alterado
- O ciclo sem CMV % por faturamento a confirmar diz qual lançamento confirmar, com o link no código; "Com ficha" vira "Faturamento com ficha ou revenda", no ciclo e no CMV do período.

## 2026-12-31 — Stock-Count 68: motivo "faturamento a confirmar" (backend)
**Módulos afetados:** stock-count (backend). Sem migração; a leitura segue desligada.
### Adicionado
- `sales.reasons` pode trazer `incomplete_value`, com os lançamentos em `sales.postings_incomplete_value`: o ciclo fica sem CMV % até o faturamento ser confirmado no lançamento, e não entra na soma do período. O CMV em R$ não muda.

## 2026-12-31 — Stock-Count 67: relatório da contagem com gráficos
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Aba "Contagem" no relatório de toda contagem validada: números da contagem e maiores faltas e sobras; diferença por grupo e por categoria, com os recontados; saiu e previsto pelas produções, com as perdas declaradas; evolução da acuracidade. Cada bloco carrega e falha sozinho.
### Alterado
- O CMV do ciclo e o "Consumo por insumo" ficam na aba "Ciclo" (`?aba=ciclo`), que só aparece quando a contagem fecha ciclo. O relatório abre na aba "Contagem".
### Corrigido
- A contagem completa que não fecha ciclo não diz mais "Contagem parcial" no relatório.
### Decisões
- A acuracidade só se compara com contagens do mesmo tipo (completa ou parcial). O insumo de uso direto em prato fica fora da comparação com as produções (decisão 118).

