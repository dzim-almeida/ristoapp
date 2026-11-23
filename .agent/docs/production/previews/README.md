# Previews das telas sem frame — `production` (parte 3)

Previews feitos pelo agente e validados pelo usuário em 2026-11-04 ([acordo](../ACORDO-LOTES.md), decisão 84). São **referência de layout e de conteúdo**: a implementação traduz cada tela para os componentes, os tokens e os padrões do sistema (decisão do usuário), não copia o preview. Os frames no Figma entram depois. Dados fictícios; o QR é ilustrativo.

| Grupo | Preview | SVG | Decisões |
|-------|---------|-----|----------|
| 1 · Cozinha | Página Separação | `Separação (Light).svg` | 59, 60, 63, 64, 80 |
| 1 · Cozinha | Separar insumo, digitando o código | `Separar Insumo - Digitar Código (Light).svg` | 60, 61 |
| 1 · Cozinha | Separar insumo, lendo o QR | `Separar Insumo - Ler QR Code (Light).svg` | 60, 61, 78, 79 |
| 1 · Cozinha | Devolver ao estoque | `Devolver ao Estoque (Light).svg` | 80 |
| 1 · Cozinha | Etiqueta da sobra | `Etiqueta da Sobra (Light).svg` | 74, 77, 80 |
| 2 · Produção | Detalhe da OP pendente com a separação | `Ordem de Produção Pendente - Separação (Light).svg` | 55, 59, 60 |
| 2 · Produção | Concluir produção com a cobertura do separado | `Concluir Produção - Cobertura do Separado (Light).svg` | 46, 54, 59, 60 |
| 2 · Produção | Nova Produção com "Separado" e ficha sem validade | `Nova Produção - Separado e Ficha sem Validade (Light).svg` | 56, 60 |
| 3 · Demais | Visão Geral de Produção com abas e alertas | `Visão Geral de Produção - Abas e Alertas (Light).svg` | 58, 59, 82 |
| 3 · Demais | Modos de conservação | `Modos de Conservação (Light).svg` | 52, 83 |
| 3 · Demais | Novo modo de conservação | `Novo Modo de Conservação (Light).svg` | 52 |
| 3 · Demais | Bloco "Validade" na ficha | `Ficha Técnica - Validade (Light).svg` | 53, 55, 56 |
| 3 · Demais | Estoque de semi-preparados com "Ver lotes" | `Estoque Semi-preparado - Ver Lotes (Light).svg` | 88 |
| 3 · Demais | Bloco "Lotes" no detalhe do insumo | `Detalhe do Insumo - Lotes (Light).svg` | 45, 49, 59, 69, 70 |
| 3 · Demais | Saída com lote | `Saída com Lote (Light).svg` | 62, 66, 68 |

## Escolhas validadas nos previews

| # | Escolha |
|---|---------|
| V1 | Cada leitura de QR já separa a porção; "Desfazer" devolve |
| V2 | Tabela da Separação agrupada por insumo, com a linha de cobertura ("Separado 2 L · Pedido pelas OPs pendentes 4 L · Faltam 2 L") |
| V3 | O diálogo de conclusão mostra o lote e a porção que o PVPS vai consumir |
| V4 | Na Nova Produção, o status segue o saldo livre; "Separado" é informativo |
| V5 | Ficha sem validade aparece bloqueada na busca da Nova Produção, com o aviso e o link para a ficha |
| V6 | A OP pendente da Visão Geral mostra o selo "Falta separar" ou "Separado" |
| V7 | A lista do estoque de semi-preparados não muda: só o botão "Ver lotes" e a nota |
| V8 | Modos de conservação sem ícones e sem citação da RDC 216 na tela |

Gerados a partir de HTML no Chromium, exportados para PDF e convertidos em SVG vetorial (`pdftocairo -svg`); o texto vira curvas.
