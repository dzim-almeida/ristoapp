# ADR-001 — Contagem como dona da baixa do bruto, vendas só analíticas e saída de serviço do semi-preparado

> **Arquivado em 2026-12-10.** Substituída pela ADR-002. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../../SUMMARY.md); decisões: [ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md](../../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md).

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-11-30, pelo usuário) e **substituída** no mesmo dia pela [ADR-002](../../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Nunca implementada. O texto abaixo fica como registro e não foi corrigido |
| Módulos | `stock_count`, `inventory`, `sales`, `recipes` (leitura), `operational`; `production` só no consumo do separado |
| Decisores | Usuário, na conversa de 2026-11-30 |
| Substitui | Em parte a [ADR-001 de `sales`](../../../sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md): o lançamento de vendas deixa de gravar no livro-razão |
| Reverte | Decisões 1, 3, 4, 6, 14, 29 e 34 do [acordo da Contagem](../../ACORDO.md) (total ou em parte); revê as decisões 28, 42, 43 e 46 do [acordo do `operational`](../../../operational/ACORDO.md) |
| Mantém | Reserva, bloqueio e custo real da OP ([acordo da produção](../../../production/ACORDO.md), decisões 4 e 14) |
| Afeta | `AGENT.md` §1; `rules/backend-architecture.md` §4 |
| Origem | [Análise consolidada](../anexos/Analise_Baixa_de_Estoque_por_Contagem.md) e a comparação de alternativas de 2026-11-30. Decisões detalhadas: [acordo da baixa](../ACORDO-BAIXA.md) |

---

## 1. Contexto

O cliente não quer que as vendas sejam a origem da baixa. Hoje só a venda baixa o que vai ao prato final: bruto, revenda e semi-preparado. A OP baixa o que reservou, e a Contagem só observa. Sem a baixa por venda, esses três consumos ficam sem dono. O projeto não está em produção e não há dado real a preservar.

A análise propôs um modelo que também retira a reserva da OP e troca a separação por uma sacola. A conferência contra o código (2026-11-30) achou quatro falhas nele:

1. **Baixa em dobro.** A referência é o saldo do início da rodada, o aceite de "movimentado" não diz se o movimento veio antes ou depois da medição, e duas contagens podem conter o mesmo insumo.
2. **Custo da OP.** O lote nasceria com o custo teórico mesmo quando a baixa é menor, criando ou sumindo valor.
3. **Contagem sem estorno.** Linha com origem não é estornável.
4. **Livro sem data do fato.** Só há `created_at`.

Duas constatações pesaram na escolha:

- A reserva não é obstáculo: com o consumo direto ainda não baixado, o livro fica acima do físico. Ela também diz quanto do bruto pode estar em OP aberta.
- A separação já faz o destino "produção" da sacola: lê o QR, deixa a porção pendente no servidor, e a conclusão da OP a consome.

## 2. Decisão

1. **A Contagem baixa o consumo direto do bruto e da revenda**, em "Validar e baixar", numa transação, com origem `stock_count`. A referência é o saldo **no momento da medição** de cada item.
2. **A validação só grava com as pendências resolvidas:** movimento manual depois da medição (antes ou depois do fato), bruto em OP aberta, sobra acima da tolerância e atestado de compras.
3. **A contagem que baixou pode ser estornada inteira**, com a senha do admin.
4. **As vendas viram análise.** O `sales` deixa de gravar no livro e expõe o consumo esperado por período.
5. **A OP não muda:** reserva, bloqueio, custo real e validade herdada continuam.
6. **O semi-preparado do serviço sai por uma saída de serviço:** porções lidas por QR, pendentes no servidor, com destino uso ou perda, confirmadas com um PIN. Usa a separação existente, com **finalidade** gravada, para a OP nunca consumir o que foi separado para o serviço.
7. **Cada linha do livro tem um significado único**, e o CMV é a soma por tipo de linha.
8. **O modelo nasce pronto para evoluir** para o plano da análise (§6), sem construir nada só para ele.

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| **Plano da análise** (sacola para tudo, OP sem reserva nem bloqueio) | Tem as falhas 1 a 4 e mexe na OP, o que o problema não exige. Fica como evolução (§6) |
| **Contagem para tudo, inclusive o semi-preparado** | Menor mudança, mas o lote vira presumido e o semi perde o rastreio por porção |
| **Toda retirada registrada, inclusive do bruto** | A única que atribui o bruto a uma pessoa, mas é a que mais pesa na rotina da cozinha |
| **Manter a baixa por venda** | É o que o cliente rejeitou |
| **Contagem só observa** (hoje) | Bruto, revenda e semi do prato final ficam sem baixa |
| **OP de prato final** | Descartada pelo usuário na análise; o motivo não está registrado |

## 4. Por que reaproveitar a separação

| | Separação evoluída (escolhida) | Tabelas novas da sacola |
|---|---|---|
| Porção pendente no servidor | Já existe | A construir |
| Consumo pela OP, validade herdada, custo real | Já existem | A refazer |
| Falta | Cabeçalho da saída de serviço, finalidade, uso, perda, vencimento | O mesmo, mais o que já existe |

O cabeçalho (autor, aparelho, destino, hora, confirmação) é uma tabela nova. As porções pendentes continuam em `stock_separations`, agora com a finalidade.

## 5. Consequências

### 5.1. Positivas

- Cada consumo tem um dono: a OP baixa a virada, a saída de serviço baixa o semi do prato final, a Contagem baixa bruto e revenda.
- O custo da OP continua igual à soma do que foi baixado.
- O erro de contagem tem volta, com o custo médio refeito.
- Nenhuma dependência nova de `stock_count` para `production`: o bruto em OP aberta vem do `inventory`.

### 5.2. Negativas e limites

- O bruto é rastreado por **janela de tempo**, não por pessoa.
- A conclusão da OP **continua bloqueando** sem saldo.
- Compra menor que o consumo da janela, sem lançamento, não deixa sinal por item: só o atestado responsabiliza.
- Semi-preparado retirado sem leitura não baixa. A Contagem mostra a diferença, e a correção é o ajuste manual de hoje.
- Bruto usado **durante** a medição, sem linha no livro, não é detectável: a orientação é contar no fechamento.
- **Volume:** 17 specs no mapeamento do acordo. A análise estimava de 12 a 16 para um plano maior, mas sem a referência por medição, sem estorno e sem a finalidade da separação.
- Reverte decisões já implementadas e verificadas (Stock-Count, Sales, Operational).

## 6. Caminho de evolução para o plano da análise

Quatro escolhas nascem no formato final:

1. **Significado das linhas do livro** (acordo, decisões 38 e 39): o livro é somente-inserção.
2. **Custo do lote = soma das linhas ligadas à OP pela referência**, qualquer que seja o momento da baixa.
3. **Cabeçalho da saída de serviço**, que pode virar a sacola e ganhar o destino "produção".
4. **Bruto em OP aberta lido por uma função só** (`get_committed_stock`). Hoje ela soma as reservas; depois, somaria o necessário que a OP já guarda (`required_base`).

**O que seria descartado:** o bloqueio da OP e as telas dele, a pendência "bruto em OP aberta" (trocada por "falta de OP") e os testes de reserva.

**Gatilhos para reavaliar**, em acordo novo:

- OPs bloqueadas com frequência por falta de saldo no sistema, com o insumo na prateleira;
- cozinha concluindo OPs com atraso, deixando o semi sem baixa;
- exigência do cliente de nunca bloquear a produção (em 2026-11-30 o usuário confirmou que não há).

Evoluir depois da produção exige tratar OPs abertas, reservas ativas e porções separadas; o mais seguro é trocar com todas as OPs encerradas.

## 7. Como reverter

Antes de dados reais: parar de gravar na validação, voltar a gravar as vendas e retirar a saída de serviço, por migração nova. Depois, as linhas com as origens novas ficam no livro, e só se impede a gravação.

## 8. Atualizações aplicadas na aprovação (2026-11-30)

- `AGENT.md` §1 (linhas de `stock-count` e `sales`: série aprovada, ainda não implementada).
- `rules/backend-architecture.md` §4: dependências aprovadas `stock_count` → `sales` e `stock_count` → `recipes`.
- Notas de revisão no [acordo da Contagem](../../ACORDO.md), nos acordos de `operational` e `sales` e na ADR-001 de `sales`, e `docs/stock-count/README.md`.

O contrato do `inventory` na regra e o `CODEMAP.md` mudam com cada spec, porque descrevem o código existente.
