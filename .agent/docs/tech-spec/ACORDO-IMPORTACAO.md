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
8. **Obrigatórios:** nome, categoria do grupo Pratos, preço no cardápio e ao menos 1 insumo com unidade e quantidade bruta. Markup vazio vale 2,80 (**revisto em 2026-12-30:** é informação no detalhe da ficha, não aviso, e não muda a situação). Opcionais: embalagem, tempo de preparo, descrição, modo de preparo, mão de obra e gastos adicionais.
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

### Nomes e textos (decididos em 2026-12-30, depois da verificação)

40. **Os nomes novos entram já na importação:** a ficha do que a cozinha prepara chama-se **preparo**, o ingrediente chama-se **insumo**, e o preço é o **preço de venda** ([ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`). Vale para a tela, a planilha e as mensagens. As decisões acima mantêm as palavras da época.
41. **A planilha da versão 1 não é aceita.** Ela recebe a mensagem do modelo antigo, que oferece o novo. Difere da Tech-spec 34, que previa ler as duas versões.
42. Com todas as fichas do arquivo já cadastradas, a barra diz "Todas as fichas deste arquivo já estão cadastradas.".

### Escolhas feitas na aprovação das specs (2026-12-30)

- Linha da planilha que não pertence a nenhuma ficha é listada num aviso à parte e não bloqueia (Tech-spec 26 D4).
- Decisões 5 e 10: produção com o nome de uma **produção** já cadastrada é ignorada; com o nome de insumo ou de prato, bloqueia (Tech-spec 26 D1).
- Decisão 20: na divisão, kg passa para g e L para ml quando 3 casas não bastam (Tech-spec 26 D2).
- Abaixo de 640 px, cada ficha da prévia vira um cartão; de 640 a 1279 px, a tabela rola para o lado com o nome fixo (Tech-spec 29 §6.8).
- "Já são de 1 prato" pede confirmação, com o custo antes e depois (Tech-spec 30 D1).
- Prato de 1 porção com rendimento antigo fica fora desta série (§7).

## 3. Consequências

- **Tela de importação** refeita: sai o cartão "Colunas dos ingredientes"; a conferência passa a separar Produções e Pratos.
- **Ficha do prato** ganha o aviso das decisões 7 e 35.
- **`inventory`:** a criação do insumo produzido passa a aceitar mínimo e máximo vazios (contrato do `public.py`).
- **Fora da tela:** log técnico da importação (decisão 19).

## 4. Endpoints e códigos de erro

As rotas atuais (`import/template`, `import/preview` e `import/confirm`, em `/api/v1/recipes/recipes/`) continuam, com contrato novo. Campos, limites e códigos de erro ficam para as specs.

## 5. Mapeamento das specs

Divisão final, de 2026-12-30, aprovada. Ordem de trabalho no [roteiro](../../specs/tech-spec/ROTEIRO-IMPLEMENTACAO-IMPORTACAO.md). Mudou em relação à preliminar: a ordem 1 ganhou as leituras do estoque que o modelo e a prévia usam, e a parte dos pratos antigos virou duas specs, uma por camada.

| Ordem | Spec | Camada | Conteúdo | Depende de |
|-------|------|--------|----------|------------|
| 1 | [Inventory 68](../../specs/inventory/completed/SPEC-68-RECIPE-IMPORT-CONTRACT-INVENTORY.md) | Backend `inventory` | Insumo produzido com limites opcionais; catálogos de insumos e modos | — |
| 2 | [Tech-spec 25](../../specs/tech-spec/completed/SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md) | Backend | Modelo Excel com as listas da empresa | 1 |
| 3 | [Tech-spec 26](../../specs/tech-spec/completed/SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md) | Backend | Leitura, validação, dependências e prévia | 1, 2 |
| 4 | [Tech-spec 27](../../specs/tech-spec/completed/SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) | Backend | Confirmação tudo ou nada e log | 1, 3 |
| 5 | [Tech-spec 28](../../specs/tech-spec/completed/SPEC-28-SINGLE-DISH-CONVERSION-TECH-SPEC.md) | Backend | Pratos antigos com mais de 1 porção | 3 (divisão) |
| 6 | [Tech-spec 29](../../specs/tech-spec/completed/SPEC-29-FRONT-IMPORT-TECH-SPEC.md) | Frontend | Tela de importação, prévia, confirmação e resultado | 3, 4 |
| 7 | [Tech-spec 30](../../specs/tech-spec/completed/SPEC-30-FRONT-SINGLE-DISH-TECH-SPEC.md) | Frontend | Aviso e confirmação na ficha do prato | 5 |

### 5.1. Onde fica cada decisão

TS = Tech-spec.

| Decisões | Spec |
|----------|------|
| 1 | TS 25 (abas), TS 26 (leitura), TS 27 (ordem de gravação) |
| 2, 34 | TS 25 e 26; TS 29 |
| 3 | Inventory 68, TS 25 |
| 4 | Inventory 68, TS 26; TS 29 (link) |
| 5 | TS 26; TS 29 (link) |
| 6 | TS 26 (divisão), TS 27 (gravação); TS 29 |
| 7, 35 | TS 28; TS 30 |
| 8, 9, 10 | TS 26 |
| 11 | Inventory 68, TS 26 e 27 |
| 12 | Inventory 68, TS 27 |
| 13 | TS 26 |
| 14 | TS 26 (dependência), TS 27 (seleção); TS 29 (marcar junto) |
| 15 | TS 25, 26 e 27 |
| 16 | TS 27; TS 29 |
| 17 | TS 26; TS 29 |
| 18 | TS 26, TS 27 (pendências); TS 29 |
| 19 | TS 27 (log); TS 29 (resumo) |
| 20 a 26, 28, 29, 31 | TS 26 (20 também na TS 28; 22 também na TS 25) |
| 27 | TS 25 e 26 |
| 30, 36, 37 | TS 26 (dados); TS 29 (comportamento) |
| 32 | TS 25 (títulos), TS 26 (mensagens) |
| 33 | TS 26 (limites), TS 27 (medição) |
| 38 | TS 27 (dados); TS 29 |
| 39 | TS 25 |

## 6. Pontos pendentes

- Medir o tempo real da prévia e da confirmação com 200 fichas antes de fixar o limite (decisão 33): critério de aceite das Tech-spec 26 e 27. Medição de partida, em 2026-12-30: gravar 200 fichas com o código atual, uma a uma, faz 6.606 consultas e leva 10,6 s com o banco local. **Prévia medida em 2026-12-30** (Tech-spec 26): 80 produções e 120 pratos de 10 ingredientes, com 1.000 insumos cadastrados, em 0,5 s (0,8 s na primeira) e 12 consultas, o mesmo número com 10 fichas. **Confirmação medida em 2026-12-30** (Tech-spec 27), com o mesmo arquivo: 3,4 s e 2.309 consultas.
- **Decidido pelo usuário em 2026-12-30:** o limite de 200 fichas vale também para o arquivo que só tem produções. Nesse extremo a gravação faz 4.229 consultas em 6,0 s (banco local): acima das 3.000 consultas previstas, aceito porque o caso é raro e o tempo fica abaixo dos 15 s.
- ~~Abrir no Excel o arquivo gerado pelo sistema.~~ **Feito pelo usuário em 2026-12-30:** a planilha nova abre corretamente.
- **Medido de novo em 2026-12-30, com o histórico** (Tech-spec 32): 80 preparos e 120 pratos em 2,7 s e 2.509 consultas; 200 preparos em 6,1 s e 4.429 consultas.

### Na integração

- ~~A importação só entra na `develop` junto com a `feat/recipes-review`.~~ **Feito em 2026-12-30** ([relatório](./RELATORIO-INTEGRACAO.md)).
- **Feito em 2026-12-31:** textos do aviso de 4 porções (`SingleDishNotice.vue` e `RecipeDataSection.vue`): rever com a Sales 24 (`d407e7f1`, em `feat/dashboard`). Com ela, a venda passa a dividir pelas porções, e o aviso não pode mais dizer que o consumo sai N vezes maior.

## 7. Fora do escopo (registrado)

- **Prato de 1 porção com rendimento antigo** (ex.: 0,45 kg, anterior à Tech-spec 13). O consumo esperado das vendas divide pelo rendimento (`sales/services/planning.py`), então sai errado nesses pratos, e a tela não deixa corrigir. Achado em 2026-12-30, ao escrever as specs. A decisão 7 cobre só mais de 1 porção. A Sales 24 (`d407e7f1`, em `feat/dashboard`) tira esse rendimento da conta do consumo esperado; resolvido em 2026-12-31, quando as branches se juntaram.
- Atualizar ficha existente pela planilha.
- Importar saldo inicial.
- Criar insumo, categoria ou modo de conservação pela importação.
- Editar os dados da ficha dentro da prévia.
- Desfazer uma importação.
