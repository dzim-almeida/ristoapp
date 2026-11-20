# Sales — Histórico de alterações

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** sales (frontend), components
### Alterado
- Histórico, Divergências e o cabeçalho do pareamento usam o `BaseFilterBar` (as abas como filtro, "Aceitar todas" no fim); o contador saiu das barras e fica no rodapé da tabela.

## 2026-11-20 — Sugestões das revisões da série aplicadas
**Módulos afetados:** sales (frontend), inventory, components
### Corrigido
- "Ritmo" lê o ritmo salvo quando o estado das vendas falha.
- Trocar o arquivo mostra "Lendo o arquivo..." e mantém o arquivo lido até a resposta.
- Pareamento: cada linha fica ocupada até a resposta da própria ação.
- Conferência sem período avisa e oferece o caminho de volta; o resultado tem nome de seção também carregando ou com erro.
### Alterado
- Erro da quantidade do registro manual calculado uma vez por linha; stories dos diálogos de resolução e estorno abrem sozinhas.

## 2026-11-20 — Verificação final da série (V1 a V14)
**Módulos afetados:** sales, components
### Corrigido
- Busca do registro manual: o Enter voltou a adicionar depois de um termo que troca as opções (`BaseCombobox`).
- Aviso do estorno: sem ponto duplo quando a justificativa termina em ponto.
### Verificado
- Envio do CSV e do `.xlsx`, pareamento, cobertura, item de revenda, conferência, confirmação, reenvio, período, resolução, estorno, lote vencido, aviso de saldo, papéis, empresa B e OP sem saldo depois de uma venda.

## 2026-11-20 — Sales 15 Divergências e estorno (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/divergencias`: cartões, busca e motivo na URL, tabela por insumo com "Resolver", "Ver lote" e a nota de cobertura parcial; o diálogo "Resolver divergência" com a baixa por lançamento, o custo do dia e o saldo depois.
- "Estornar lançamento" no resultado: justificativa de 10 a 400 caracteres e senha; senha errada fica no campo.
- "Como funciona" na própria página, como no frame.

## 2026-11-20 — Sales 14 Conferência e resultado (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/novo/conferencia`: cartões, avisos (sobreposição, arquivo estornado, fichas inativas), tabela com os problemas primeiro e o lote do semi-preparado; "Confirmar lançamento" uma vez só.
- `/vendas/:postingId`: cabeçalho com o selo, aviso de confirmação, cartões, insumos abaixo do mínimo e consumo por insumo.

## 2026-11-20 — Sales 13 Registro manual (telas)
**Módulos afetados:** sales (frontend), components
### Adicionado
- Modo "Registrar manualmente" (`?modo=manual`): busca em três grupos, "Marcar como revenda e adicionar", lista com quantidades e o contador do rodapé.

## 2026-11-20 — Sales 12 Pareamento (telas)
**Módulos afetados:** sales (frontend), components
### Adicionado
- `/vendas/novo/pareamento`: abas, grupos "Sem valor de venda" e "Mais vendidos", sugestões, "Aceitar todas", ligação a ficha, item de revenda ou Ignorar, e o cartão de cobertura.

## 2026-11-19 — Sales 11 Envio e período (telas)
**Módulos afetados:** sales (frontend)
### Adicionado
- `/vendas/novo`: envio do arquivo (multipart, 60 s), colunas detectadas ou salvas, linhas descartadas, período sugerido, duração e aviso de sobreposição; o rascunho fica só em memória.

## 2026-11-19 — Sales 10 Menu, histórico e ritmo (telas)
**Módulos afetados:** sales (frontend), router, components
### Adicionado
- Menu "Vendas" (só admin), histórico com cartões, filtros na URL, lembrete de atraso e o diálogo do ritmo; cabeçalho "Módulo de vendas" e códigos na cor da marca.
