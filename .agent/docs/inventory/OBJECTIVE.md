# Objetivos da Fase 1 — Cadastro de Insumos

A fase 1 entrega um cadastro de insumos confiável, com estoque inicial já valorado em reais e registrado em um livro-razão, pronto para receber o motor transacional sem migração.

## Objetivos

Sete objetivos definem a fase; ela está concluída quando todos os critérios de aceite forem atendidos.

| # | Objetivo | Entrega | Critério de aceite |
| --- | --- | --- | --- |
| 1 | Cadastrar insumos sem duplicidade | Formulário de insumo com busca de nome parecido e pop-up "cadastrar outro" | Nome normalizado idêntico é bloqueado; nomes semelhantes geram aviso; "Sim" no pop-up abre formulário limpo |
| 2 | Dar ao restaurante controle das próprias categorias | Cadastro de categorias, com atalho no formulário de insumo | Categoria criada sem sair do cadastro; com insumos vinculados, só pode ser inativada |
| 3 | Aceitar quantidades e preços na unidade que o operador usa | Entrada em kg, g, l, ml, un ou embalagem, convertida para a unidade base | "10 latas de 1,2 kg" grava 12.000 g; conversão entre grandezas só por embalagem com fator |
| 4 | Fazer o estoque nascer valorado | Custo inicial obrigatório e regra de valoração por insumo | Insumo com quantidade > 0 não salva sem custo; listagem mostra valor em R$ pela regra escolhida |
| 5 | Garantir um saldo rastreável desde o primeiro registro | Tabela de movimentações com lançamento `SALDO_INICIAL` | Saldo da listagem = soma dos lançamentos; `UPDATE` e `DELETE` bloqueados no banco |
| 6 | Preservar histórico em vez de apagar dados | Status ativo/inativo, exclusão e troca de unidade base controladas | Exclusão e troca de unidade só para insumo recém-criado; troca via estorno, sem editar o lançamento original |
| 7 | Registrar quem mudou o quê e quando | Log de auditoria separado do livro-razão | Toda edição, inativação, exclusão e troca de regra gera registro com de/para, usuário e data |

## Fora desta fase

Ficam para fases seguintes: fornecedores, a interface do motor transacional (modal de movimentação, saídas manuais, cards e histórico filtrável), lotes, compras e notas fiscais, fichas técnicas, inventário e relatórios. A estrutura de dados da fase 1 já comporta essas entregas sem migração.
