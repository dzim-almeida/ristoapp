# Acordo — Importação de pratos e produções (`tech-spec` + `inventory`)

_Última atualização: 2026-12-30 · Status: fechado (lotes 1 a 4 e decisões menores aceitas pelo usuário). [Planilha](./MODELO-PLANILHA-IMPORTACAO.md) e [telas](./figma/LINKS.md) aprovadas em 2026-12-30; pendências em §6._

Complementa o [acordo do módulo](./ACORDO.md). Substitui a importação de pratos em blocos, já implementada.

## 1. Contexto

### 1.1. Pedido do usuário

- Refazer a importação de **pratos** e criar a de **produções**.
- Ordem do trabalho: acordo, design inferido do que o sistema já tem, modelo de planilha com a identidade do RistoApp, specs, implementação. **Cada etapa só começa com a ordem do usuário.**

### 1.2. Fatos do sistema que moldaram as decisões

| Fato | Fonte |
|------|-------|
| A importação atual grava sempre `final_dish`; não existe a de produção | `backend/src/modules/recipes/services/imports.py:336` |
| Toda produção cria um insumo produzido de mesmo nome (relação 1:1) | `backend/src/modules/recipes/services/recipes.py` (`stage_recipe`) |
| O custo do prato divide por `portions`; o consumo esperado das vendas não usa `portions`. Um prato lançado com as quantidades de 4 porções gera consumo esperado 4 vezes maior. As vendas **não baixam** estoque desde a revisão de 2026-11-30 (**corrigido**: no lote 2 da conversa isto foi dito como baixa de estoque) | `backend/src/modules/recipes/costing.py`, `backend/src/modules/sales/services/planning.py:85`, [acordo de vendas](../sales/ACORDO.md) |
| A categoria da ficha precisa estar ativa e no grupo do tipo dela (Pratos ou Produção) | Tech-spec 20 |
| Até 5 níveis de produção dentro de produção | `backend/src/modules/recipes/constants.py` (`MAX_SUB_RECIPE_LEVELS`) |
| O serviço do insumo produzido exige mínimo e máximo, mas as colunas aceitam vazio desde o Inventory 43 | `backend/src/modules/inventory/services/semi_prepared.py` |
| Ficha não tem exclusão: só inativação | `backend/src/modules/recipes/routers/recipes.py` |
| Prévia e confirmação com `file_hash`, sem guardar o arquivo | [ADR-002 de vendas](../sales/adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md) e `services/imports.py` |

## 2. Decisões

### Escopo

1. **Um arquivo para os dois tipos.** As produções são cadastradas primeiro, em ordem de dependência; depois os pratos.
2. **Só o modelo oficial RistoApp, em Excel (`.xlsx`).** Saem a associação de colunas e o CSV.
3. **O modelo traz as listas da empresa:** insumos, categorias e modos de conservação ativos. Sem custos e sem saldos.
4. **Insumo que não existe bloqueia a ficha.** A prévia junta todos os insumos que faltam numa lista única, com link para cadastrá-los. Só falta o que não está no Estoque **nem** entre as produções do arquivo. A importação não cria insumo, categoria nem modo.
5. **Só fichas novas.** A que já existe é ignorada, com link para abri-la.

### Prato

6. **"Rende quantos pratos"** (vazio = 1). O sistema divide as quantidades, a mão de obra e os gastos adicionais, e grava a ficha de 1 prato. A prévia mostra os valores já divididos. O preço no cardápio é o de 1 prato e não é dividido.
7. **Pratos já cadastrados com mais de 1 porção:** aviso na ficha com "Dividir por N" ou "Já são de 1 prato". Spec própria. O consumo esperado de vendas já lançadas não é recalculado.
8. **Obrigatórios:** nome, categoria do grupo Pratos, preço no cardápio e ao menos 1 insumo com unidade e quantidade bruta. Markup vazio vale 2,80, com aviso. Opcionais: embalagem, tempo de preparo, descrição, modo de preparo, mão de obra e gastos adicionais.
9. **Líquida ou fator de correção** (vale para os dois tipos). Os dois vazios: vale o fator do cadastro do insumo. Os dois preenchidos e em desacordo: bloqueia, com o motivo.

### Produção

10. **Obrigatórios:** nome, categoria do grupo Produção, unidade (kg, L ou un), quantidade produzida, ao menos 1 insumo e ao menos 1 modo de conservação. Opcionais: tempo, descrição, modo de preparo, mão de obra e perdas do lote. As quantidades são do lote inteiro, sem divisão. Nome igual ao de uma ficha ou insumo existente bloqueia.
11. **Estoque mínimo e máximo opcionais.** Vazios, o insumo produzido nasce com "limites pendentes".
12. **Sem saldo inicial.** O saldo entra por ordem de produção ou ajuste.
13. **Modo de conservação:** prazo vazio usa o padrão do modo, com aviso. O primeiro modo da produção é o padrão. Prazo acima do teto bloqueia.
14. **Dependência:** marcar um prato marca junto as produções do arquivo que ele usa. Produção com erro bloqueia as fichas que dependem dela, com o motivo. Ciclo bloqueia e mostra o caminho. Vale o limite de 5 níveis.

### Prévia e confirmação

15. **Papéis:** administrador e estoquista importam os dois tipos.
16. **Tudo ou nada** entre as fichas selecionadas. A confirmação valida de novo e pede nova prévia se algo mudou.
17. **A correção é feita no Excel.** A prévia lista **todos** os erros de cada ficha, com aba, linha e campo.
18. **Insumo sem custo não bloqueia:** importa com aviso, dizendo quais são.
19. **Sem desfazer.** Antes de gravar, um resumo ("12 produções e 38 pratos, 5 com aviso") avisa que não há como desfazer. Cada importação vai para o log técnico.

### Decisões menores

20. Valores em R$ arredondam para 2 casas; quantidades, para 3. A prévia mostra o valor final.
21. Número digitado como texto ambíguo ("1.500") é recusado.
22. Unidades: kg, g, L, ml e un. Variações comuns ("gr", "und") são aceitas.
23. Fator de correção só a partir de 1,00.
24. Insumo repetido na mesma ficha: soma as quantidades e avisa.
25. O nome fica como foi digitado.
26. Porções do lote da produção vazias valem 1.
27. Saem do modelo: peso, tamanho, código, outros valores, preço ideal, marca, custos e lucro. O preço da embalagem entra em "Gastos adicionais".
28. Tempo de preparo em minutos inteiros.
29. Nome repetido no arquivo bloqueia todas as fichas com esse nome.
30. Fichas válidas já vêm marcadas.
31. Categoria aceita singular e plural. Acaba a troca automática de "Molho" por "Bases, Molhos & Caldos"; a mensagem indica o grupo certo.
32. Mensagens sempre em português, com o nome do campo como está na planilha.
33. Limites: 5 MB e até 200 fichas por arquivo. O 200 é estimativa (§6).
34. O modelo antigo, em blocos, deixa de ser aceito. A mensagem oferece o novo.
35. Pratos antigos com "Outros valores": o aviso da decisão 7 oferece somá-los aos gastos adicionais, sem mudar o custo total.

### Decisões do design (aprovadas em 2026-12-30)

36. **"Conferir de novo"** refaz a prévia com o mesmo arquivo, sem reenvio, depois que a pessoa cadastra um insumo que faltava.
37. **Desmarcar uma produção** desmarca os pratos do arquivo que a usam, com aviso e opção de marcar de novo.
38. **Tela de resultado** após a confirmação, com o que falta completar (limites do estoque, insumos sem custo, fichas que ficaram de fora).
39. **O modelo baixado vem vazio**, sem as linhas de exemplo.

## 3. Consequências

- **Tela de importação** refeita: sai o cartão "Colunas dos ingredientes"; a conferência passa a separar Produções e Pratos.
- **Ficha do prato** ganha o aviso das decisões 7 e 35.
- **`inventory`:** a criação do insumo produzido passa a aceitar mínimo e máximo vazios (contrato do `public.py`).
- **Fora da tela:** log técnico da importação (decisão 19).

## 4. Endpoints e códigos de erro

As rotas atuais (`import/template`, `import/preview` e `import/confirm`, em `/api/v1/recipes/recipes/`) continuam, com contrato novo. Campos, limites e códigos de erro ficam para as specs.

## 5. Mapeamento preliminar das specs

A numeração e a divisão final saem da etapa das specs.

| Ordem | Camada | Conteúdo | Depende de |
|-------|--------|----------|------------|
| 1 | Backend `inventory` | Insumo produzido com limites opcionais | — |
| 2 | Backend `recipes` | Modelo novo com as listas da empresa | — |
| 3 | Backend `recipes` | Leitura, validação, dependências e prévia | 2 |
| 4 | Backend `recipes` | Confirmação tudo ou nada e log | 1, 3 |
| 5 | Frontend | Tela de importação e prévia | 3, 4 |
| 6 | Backend e frontend | Pratos antigos com mais de 1 porção | — |

## 6. Pontos pendentes

- Medir o tempo real da prévia e da confirmação com 200 fichas antes de fixar o limite (decisão 33).
- Abrir no Excel o arquivo gerado pelo sistema (o exemplo foi conferido só no LibreOffice).

## 7. Fora do escopo (registrado)

- Atualizar ficha existente pela planilha.
- Importar saldo inicial.
- Criar insumo, categoria ou modo de conservação pela importação.
- Editar os dados da ficha dentro da prévia.
- Desfazer uma importação.
