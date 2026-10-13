# Cadastro de Insumos e Livro-Razão de Estoque — Especificação Fase 1

## 1. Objetivo e escopo

A fase 1 entrega o cadastro e a listagem de insumos já apoiados em um livro-razão de movimentações. O saldo e o valor de cada insumo nascem de lançamentos, nunca de um campo editável, para que o motor transacional possa ser ligado depois sem migração.

**Dentro da fase 1:**

- Cadastro, edição, consulta, inativação e exclusão controlada de insumos.
- Cadastro de categorias pelo próprio restaurante.
- Quantidade e custo iniciais informados em kg, g, l, ml, un ou por embalagem, gravados como primeiro lançamento do livro-razão.
- Regra de valoração por insumo (média ponderada ou última compra).
- Tabela de equivalência de embalagens (incluindo unidades quebradas, como lata de 1,2 kg).
- Tabela de movimentações (livro-razão) e log de auditoria separado.

**Fora da fase 1:**

- Fornecedores e vínculo insumo × fornecedor.
- Interface do motor transacional: modal de movimentação rápida, saídas manuais, cards e histórico filtrável.
- Lotes, compras e notas fiscais.
- Produtos de venda, fichas técnicas, inventário, perdas e relatórios gerenciais.

## 2. Categorias

Cada restaurante cria e mantém suas próprias categorias; o sistema não traz uma lista fixa. Para agilizar a implantação, o restaurante pode partir de uma sugestão inicial (Laticínios, Carnes, Hortifrúti, Secos, Bebidas, Descartáveis), editável e removível.

| Campo | Obrigatório | Regra |
| --- | --- | --- |
| Nome | Sim | Único por restaurante, sem diferenciar maiúsculas e acentos |
| Status | Sim | Ativa / inativa |

Regras:

- A categoria pode ser criada em tela própria ou direto no formulário de insumo (opção "+ Nova categoria" na lista), sem sair do cadastro.
- Categoria sem insumos vinculados pode ser excluída; com insumos, apenas inativada.
- Categoria inativa não aparece para novos cadastros, mas continua exibida nos insumos que já a usam.
- Criação, renomeação, inativação e exclusão vão para o log de auditoria.

## 3. Cadastro base do insumo

O formulário define a identidade do insumo, sua grandeza de consumo e o estoque de partida com custo. Ao salvar, o insumo e seu primeiro lançamento são gravados na mesma transação.

| Campo | Obrigatório | Tipo | Regra |
| --- | --- | --- | --- |
| Nome do insumo | Sim | Texto | Único no restaurante, sem diferenciar maiúsculas e acentos ("Mussarela" = "mussarela") |
| Categoria | Sim | Lista | Categorias ativas do restaurante, com atalho "+ Nova categoria" |
| Unidade base | Sim | Lista: g, ml, un | Forma de consumo na cozinha; ver seção 4 |
| Quantidade inicial | Sim | Decimal + unidade de entrada | ≥ 0; informada em kg, g, l, ml, un ou embalagem; convertida para a base |
| Custo inicial | Sim se quantidade > 0 | Moeda + forma | Valor total pago ou preço por unidade de entrada; ver seção 5 |
| Regra de valoração | Sim | Lista: Média ponderada, Última compra | Escolhida por insumo; padrão sugerido: média ponderada |
| Estoque mínimo | Sim | Decimal | ≥ 0 e menor que o máximo, na unidade base |
| Estoque máximo | Sim | Decimal | Maior que o mínimo, na unidade base |
| Descrição técnica | Não | Texto longo | Especificações, marca preferida, armazenamento |
| Embalagens | Não | Lista | Pode ser preenchida no cadastro; ver seção 4 |

**Busca de nome parecido.** Ao digitar o nome, o sistema mostra insumos existentes com grafia semelhante ("Mussarela" × "Muçarela"), comparando o nome normalizado (sem acentos e minúsculo) por similaridade. É só um aviso: o operador pode seguir com o cadastro, exceto se o nome normalizado for idêntico, caso em que o salvamento é bloqueado.

**Pop-up "cadastrar outro".** Ao salvar, o sistema confirma e pergunta: "Insumo cadastrado. Deseja cadastrar outro?"

1. "Sim" abre o formulário totalmente limpo, sem manter nenhum valor do insumo anterior.
2. "Não" volta para a listagem de insumos.

**Listagem.** Exibe nome, categoria, saldo atual na unidade base, valor do estoque em R$, regra de valoração e status. Saldo e valor são calculados a partir do livro-razão. Filtros mínimos: nome, categoria e status (ativo por padrão).

## 4. Unidades, conversões e embalagens

A unidade base segue a forma de consumo; a unidade de entrada é livre dentro da mesma grandeza. Todo lançamento é convertido e gravado na unidade base.

**Unidade base (uma por insumo):**

| Grandeza | Unidade base | Unidades de entrada aceitas sem embalagem |
| --- | --- | --- |
| Massa | g | kg (× 1.000), g (× 1) |
| Volume | ml | l (× 1.000), ml (× 1) |
| Contagem | un | un (× 1) |

Conversões entre grandezas (kg para um insumo em ml, ou kg para um insumo em un) não são automáticas, porque dependem de densidade ou peso médio. Elas só existem por meio de uma embalagem com fator explícito.

**Embalagens e unidades quebradas.** Cada insumo pode ter várias embalagens, cada uma com um fator em unidade base. Unidades quebradas são embalagens comuns com fator decimal: uma "Lata 1,2 kg" de milho tem fator 1.200 g. A embalagem pode ser criada já no cadastro do insumo, para lançar o saldo inicial como "10 latas".

Exemplo: Mussarela (unidade base: g)

| Embalagem | Fator (g) | Lançamento | Entrada no estoque |
| --- | --- | --- | --- |
| Caixa comercial | 20.000 | 3 caixas | 60.000 g |
| Peça | 2.000 | 5 peças | 10.000 g |
| kg (conversão fixa) | 1.000 | 1,5 kg | 1.500 g |
| g (unidade base) | 1 | 500 g | 500 g |

Regras:

- O fator é sempre maior que zero e aceita decimais (lata de 2,7 kg = 2.700 g).
- O nome da embalagem é único dentro do insumo.
- As conversões fixas (kg, g, l, ml, un) são do sistema e não aparecem como embalagens editáveis.
- Embalagem já usada em lançamentos não é excluída, apenas inativada.
- Alterar o fator vale só para lançamentos futuros; cada lançamento guarda o fator aplicado na época.

**Critérios para o operador.** Duas perguntas definem o cadastro de itens como a lata de milho:

- *Base g ou un?* Se as receitas usam "200 g de milho", a base é g e a lata é embalagem. Se a lata é sempre aberta inteira (ex.: leite condensado no pudim), a base é un.
- *Peso bruto ou drenado?* O fator deve usar o peso que a cozinha realmente consome. Usar o peso bruto de uma conserva infla o estoque virtual.

## 5. Valoração do estoque

O estoque nasce valorado: o custo inicial é obrigatório quando a quantidade inicial é maior que zero e entra no livro-razão junto com ela. Cada insumo tem sua própria regra de valoração, escolhida no cadastro.

**Custo inicial.** O operador informa o custo da forma mais natural para ele:

- Preço por unidade de entrada: R$ 45,00 por kg, R$ 12,90 por lata.
- Valor total pago: R$ 129,00 pelas 10 latas.

O sistema grava o valor total e deriva o custo por unidade base com 8 casas decimais. Gravar o total evita erros de arredondamento em unidades quebradas. Exemplo: 10 latas de 1,2 kg por R$ 129,00 = 12.000 g a R$ 0,01075/g.

**Regras de valoração:**

| Regra | Como calcula | Quando faz sentido |
| --- | --- | --- |
| Média ponderada | Soma dos valores totais das entradas com custo ÷ soma das quantidades em unidade base | Preço oscilante; suaviza picos |
| Última compra | Custo por unidade base do lançamento com custo mais recente | Reajuste frequente; reflete o custo de reposição |

Entradas com custo são o saldo inicial e as compras. Saídas e ajustes de inventário não alteram o custo, apenas a quantidade. Enquanto só existir o saldo inicial, as duas regras dão o mesmo resultado.

**Exemplo: Mussarela, saldo atual de 15.000 g.**

| Lançamento | Quantidade | Valor total | Custo por kg |
| --- | --- | --- | --- |
| 2ª entrada: 2 peças | 4.000 g | R$ 200,00 | R$ 50,00 |
| Saldo inicial: 1 caixa | 20.000 g | R$ 900,00 | R$ 45,00 |

- Média ponderada: R$ 1.100,00 ÷ 24.000 g = R$ 45,83/kg; estoque vale R$ 687,50.
- Última compra: R$ 50,00/kg; estoque vale R$ 750,00.
- Uma média simples daria R$ 47,50/kg, dando às 2 peças o mesmo peso da caixa de 20 kg. A ponderada evita essa distorção.

Trocar a regra de um insumo muda o valor do estoque na hora, sem gerar lançamento (o valor é derivado). A troca é registrada no log de auditoria com usuário, data e regra anterior.

## 6. Livro-razão de movimentações

O saldo de um insumo é sempre a soma dos seus lançamentos: créditos (+) menos débitos (−). Nenhum saldo é campo editável no banco. A fase 1 cria a tabela e grava nela o saldo inicial; a interface do motor transacional vem depois, sem alterar a estrutura.

**O que a fase 1 grava:**

- No cadastro, um lançamento do tipo `SALDO_INICIAL` com quantidade, unidade ou embalagem informada, fator aplicado e valor total.
- Na alteração da unidade base ou na exclusão de um insumo recém-criado, os lançamentos descritos na seção 7.
- Quantidade inicial zero não gera lançamento.

**Imutabilidade.** Lançamentos nunca sofrem `UPDATE` ou `DELETE` pela aplicação; o bloqueio é feito por permissão do usuário de banco ou por trigger. Correções entram como novo lançamento de estorno ou ajuste. A única exceção é a exclusão física de um insumo que só tem o saldo inicial (seção 7).

**Tipos de lançamento previstos:**

| Tipo | Sinal | Exige custo | Fase |
| --- | --- | --- | --- |
| SALDO\_INICIAL | + | Sim | 1 |
| ESTORNO | Oposto ao original | Copia o original | 1 (troca de unidade base) |
| ENTRADA | + | Sim | Motor transacional |
| SAIDA\_PRODUCAO | − | Não (usa o custo vigente) | Motor transacional |
| PERDA | − | Não (usa o custo vigente) | Motor transacional |
| AJUSTE\_INVENTARIO | + ou − | Não (usa o custo vigente) | Motor transacional |

**Motor transacional (próxima fase).** Mantido do documento original, apoiado nesta tabela:

- Modal de movimentação rápida para entradas (+) e saídas/desperdícios (−), com seleção do lote de origem e motivo obrigatório, processado no servidor.
- Saída manual por uso operacional, transferência de praça ou refação, informada em unidade base ou embalagem.
- Toda saída exige categoria: Saída para Produção / Uso, Perda / Desperdício ou Ajuste de Inventário.
- Histórico com Data/Hora, Tipo, Quantidade, Preço Unitário, Valor Total, Usuário e Dispositivo; cards de totalização de Entradas e Saídas (R$ e quantidade); API filtrável por data, tipo e classificação.

**Desempenho.** A listagem calcula o saldo com `SUM` por insumo, apoiada em índice (insumo, data). Se o volume crescer, um saldo consolidado pode ser mantido por trigger na mesma transação; ele continua sendo cache derivado, nunca editado.

## 7. Ciclo de vida do insumo

Um insumo é "recém-criado" enquanto não tiver lançamentos além do saldo inicial (ou nenhum, se a quantidade inicial foi zero), isto é, enquanto seu único lançamento possível for o `SALDO_INICIAL`. Esse mesmo critério libera a exclusão física e a troca da unidade base; depois do primeiro lançamento adicional, o insumo só pode ser inativado.

| Ação | Permitida quando | O que acontece no livro-razão | Auditoria |
| --- | --- | --- | --- |
| Editar dados cadastrais | Sempre | Nada | Diff dos campos alterados |
| Alterar quantidade ou custo inicial | Nunca pelo formulário | Correção via lançamento de ajuste (motor transacional) | — |
| Trocar unidade base | Só recém-criado | `ESTORNO` do saldo inicial + novo `SALDO_INICIAL` na nova base, com quantidade e custo reinformados; a linha original fica intacta | Unidade anterior e nova |
| Inativar | Sempre | Nada; saldo e histórico preservados | Ação e usuário |
| Reativar | Insumo inativo | Nada | Ação e usuário |
| Excluir | Só recém-criado | Exclusão física do insumo e do seu `SALDO_INICIAL`, em cascata | Snapshot completo do insumo e do lançamento excluídos |

Regras:

- Insumo inativo some da listagem padrão (aparece com filtro de status) e não pode receber novos lançamentos.
- A exclusão física é a única exceção à imutabilidade do livro-razão e só existe porque nenhum outro registro depende do saldo inicial. O snapshot na auditoria preserva o rastro do que foi apagado.
- Como cada grandeza tem uma única base, trocar a unidade base sempre muda de grandeza (ex.: g para un). Os fatores das embalagens perdem o sentido e precisam ser reinformados na mesma operação.

## 8. Histórico de alterações (auditoria)

Alterações cadastrais ficam em um log de auditoria separado do livro-razão. O livro-razão responde "quanto tenho e quanto vale" por soma; a auditoria responde "quem mudou o quê e quando" por diff de campos.

| Vai para o livro-razão | Vai para a auditoria |
| --- | --- |
| Toda mudança de quantidade ou custo do estoque | Nome, categoria, descrição, mínimo e máximo |
| Saldo inicial, estornos e, no futuro, entradas, saídas e ajustes | Regra de valoração |
|  | Status (inativar, reativar) e exclusão |
|  | Unidade base, embalagens e fatores |
|  | Categorias (criar, renomear, inativar, excluir) |

Cada registro guarda entidade (insumo, categoria, embalagem), id, ação, alterações no formato de/para, usuário, dispositivo e data/hora. O log é somente inserção, como o livro-razão.

Na fase 1, o histórico fica disponível em uma aba ou painel do próprio insumo, em ordem decrescente de data.

## 9. Modelo de dados

Cinco tabelas cobrem a fase 1; colunas do motor transacional (lote, dispositivo) já nascem nulas para não exigir migração. Exemplo em PostgreSQL; quantidades e valores sempre em `NUMERIC`, nunca `float`.

```sql
CREATE TABLE categorias (
  id              BIGSERIAL PRIMARY KEY,
  restaurante_id  BIGINT NOT NULL,
  nome            VARCHAR(80) NOT NULL,
  nome_normalizado VARCHAR(80) NOT NULL,   -- minúsculo, sem acento
  ativo           BOOLEAN NOT NULL DEFAULT true,
  UNIQUE (restaurante_id, nome_normalizado)
);

CREATE TABLE insumos (
  id               BIGSERIAL PRIMARY KEY,
  restaurante_id   BIGINT NOT NULL,
  categoria_id     BIGINT NOT NULL REFERENCES categorias(id),
  nome             VARCHAR(120) NOT NULL,
  nome_normalizado VARCHAR(120) NOT NULL,
  unidade_base     VARCHAR(2) NOT NULL CHECK (unidade_base IN ('g','ml','un')),
  regra_valoracao  VARCHAR(20) NOT NULL CHECK (regra_valoracao IN ('MEDIA_PONDERADA','ULTIMA_COMPRA')),
  estoque_minimo   NUMERIC(14,4) NOT NULL CHECK (estoque_minimo >= 0),
  estoque_maximo   NUMERIC(14,4) NOT NULL,
  descricao        TEXT,
  ativo            BOOLEAN NOT NULL DEFAULT true,
  criado_em        TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (estoque_maximo > estoque_minimo),
  UNIQUE (restaurante_id, nome_normalizado)
);

CREATE TABLE embalagens (
  id         BIGSERIAL PRIMARY KEY,
  insumo_id  BIGINT NOT NULL REFERENCES insumos(id) ON DELETE CASCADE,
  nome       VARCHAR(60) NOT NULL,
  fator      NUMERIC(14,4) NOT NULL CHECK (fator > 0),  -- em unidade base
  ativo      BOOLEAN NOT NULL DEFAULT true,
  UNIQUE (insumo_id, nome)
);

CREATE TABLE movimentacoes_estoque (
  id                   BIGSERIAL PRIMARY KEY,
  insumo_id            BIGINT NOT NULL REFERENCES insumos(id) ON DELETE CASCADE,
  tipo                 VARCHAR(30) NOT NULL,     -- SALDO_INICIAL, ESTORNO, ENTRADA, ...
  estorno_de_id        BIGINT REFERENCES movimentacoes_estoque(id),
  quantidade_informada NUMERIC(14,4) NOT NULL,
  unidade_informada    VARCHAR(10),              -- kg, g, l, ml, un (sem embalagem)
  embalagem_id         BIGINT REFERENCES embalagens(id),
  fator_aplicado       NUMERIC(14,4) NOT NULL,   -- snapshot do fator da época
  quantidade_base      NUMERIC(14,4) NOT NULL CHECK (quantidade_base <> 0),  -- com sinal
  valor_total          NUMERIC(14,2),            -- informado pelo usuário
  custo_unitario_base  NUMERIC(18,8),            -- derivado: valor_total / quantidade_base
  lote_id              BIGINT,                   -- motor transacional
  usuario_id           BIGINT NOT NULL,
  dispositivo_id       VARCHAR(100),
  criado_em            TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK ((unidade_informada IS NULL) <> (embalagem_id IS NULL))
);
CREATE INDEX ON movimentacoes_estoque (insumo_id, criado_em);

CREATE TABLE auditoria (
  id             BIGSERIAL PRIMARY KEY,
  restaurante_id BIGINT NOT NULL,
  entidade       VARCHAR(30) NOT NULL,   -- insumo, categoria, embalagem
  entidade_id    BIGINT NOT NULL,
  acao           VARCHAR(20) NOT NULL,   -- criar, editar, inativar, reativar, excluir
  alteracoes     JSONB,                  -- {"campo": {"de": ..., "para": ...}} ou snapshot
  usuario_id     BIGINT NOT NULL,
  dispositivo_id VARCHAR(100),
  criado_em      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Pontos de implementação:

- O `ON DELETE CASCADE` de `movimentacoes_estoque` só deve ser acionado pela rotina de exclusão de insumo recém-criado; a aplicação valida a regra antes.
- O bloqueio de `UPDATE` e `DELETE` em `movimentacoes_estoque` e `auditoria` fica no banco (permissão ou trigger), não apenas na aplicação.
- A busca de nome parecido pode usar a extensão `pg_trgm` sobre `nome_normalizado`.

## 10. Pontos em aberto e próximos passos

> **Estado (2026-10-13) — atualização pedida pelo usuário:** as perguntas 1, 4 e 6 foram respondidas no [acordo da fase 1](./ACORDO.md) (fechado em 2026-10-07), pelas decisões 4, 11 e 16, e estão implementadas (Inventory 01–08). A [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md) (2026-10-13) revisou depois as decisões 4 e 16: o custo médio móvel passou a ser o único critério de valoração. Onde este plano diverge do acordo ou da ADR, valem eles (ACORDO §3.1).

Todas as perguntas do documento original estão respondidas. As duas primeiras já estavam: categorias são do restaurante e a regra de valoração era escolhida por insumo (substituída pela ADR-001: não há mais regra a escolher). As demais foram fechadas no acordo:

| # | Pergunta | Resposta | Onde |
| --- | --- | --- | --- |
| 1 | A média ponderada considera todo o histórico ou só um período (ex.: últimos 90 dias)? | Nenhum dos dois: vale o **custo médio móvel**. A cada entrada com custo, novo custo = (saldo × custo atual + valor da entrada) ÷ (saldo + quantidade da entrada), e cada lançamento guarda o custo médio após ele. Na tela, o rótulo é "Custo médio". Substitui também a "média dos últimos 3 meses" do Figma. É o **único critério de valoração**: "Última compra" deixou de ser regra e virou informação de todo insumo, sem efeito em nenhum valor | [ACORDO](./ACORDO.md) decisão 4; [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md) |
| 4 | Estoque mínimo e máximo servirão para alertas ou sugestão de compra? | Para **alertas de nível na listagem**. Faixas calculadas na leitura: Sem estoque (saldo ≤ 0), Crítico (≤ 50% do mínimo), Baixo (< mínimo), Ideal (entre mínimo e máximo) e Excesso (> máximo). A lista filtra por faixa e tem o card "Abaixo do mínimo". Sugestão de compra e notificação push ficam fora da fase 1 | [ACORDO](./ACORDO.md) decisões 11 e 21 |
| 6 | Quem pode cadastrar, editar, inativar e excluir insumos e categorias? | **Ver** insumos, categorias, saldo, nível e histórico: todos. **Valores em R$**: admin e stockist (para o cook, a API devolve `null`). **Insumos e embalagens** (cadastrar, editar, inativar, reativar, excluir recém-criado, trocar a unidade base): admin e stockist. **Categorias** (cadastrar, editar, inativar, reativar, excluir, usar sugeridas): só admin | [ACORDO](./ACORDO.md) decisão 16 |
