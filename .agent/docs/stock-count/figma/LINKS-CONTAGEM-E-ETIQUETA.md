# Links dos frames no Figma — série da contagem e da etiqueta

Arquivo **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`), página **"RistoApp - Contagem e Etiqueta"** (`1504:1190`). As páginas originais não mudam. A seção `1504:1191` ("0 · Peças") guarda os ícones Lucide do projeto usados nos frames. Cada rodada tem uma ou mais seções, com frames de 1280 px na casca do app ou do aparelho.

> **Recriado em 2026-12-03 a partir do Figma.** O arquivo original da sessão de design não foi commitado e se perdeu. Os `node-id` vêm da página. O registro R1 a R20 (§2) foi refeito com o acordo (Revisão 6), o [progresso](../archive/PROGRESSO-CONTAGEM-E-ETIQUETA.md) e as specs concluídas.

> **Rodada 5 aprovada em 2026-12-06** (correções da ADR-003, decisões 142 a 178). As specs de frontend 10 a 15 (passos 10 a 15 do roteiro, telas) podem ser revisadas com os frames aprovados. A troca do rótulo "Esperado" por "Estoque atual" vale para os frames aprovados das rodadas 1 a 4 e para as telas da rodada 5, e está **pendente de execução no Figma**: será feita na sessão de revisão das specs de frontend, não na de documentos. Nenhum frame foi alterado nesta data.

## 1. Situação por rodada

| Rodada | Seções | Frames | Situação |
|--------|--------|--------|----------|
| 1 · Cozinha | A a D | 47 | ✅ Aprovada |
| 2 · Contagem | E e F | 36 (inclui as cópias "b" da leitura única e duas propostas da Conferência) | ✅ Aprovada; vale a F01b e as cópias "b" (R17) |
| 3 · Gerência | G e H | 17 (12 telas e 5 propostas do bloco de CMV) | ✅ Aprovada em 2026-12-03; o bloco "CMV da semana" segue a G01f |
| 4 · Ajustes | I (com J), K, L, M e N | 19 | ✅ Aprovada em 2026-12-03, bloco a bloco |
| 5 · Correções da ADR-003 | Seção `1823:7192` | 15 (cópias novas; os originais não foram alterados) | ✅ Aprovada em 2026-12-06 (ver §4, "Rodada 5"); a troca de "Esperado" por "Estoque atual" está aprovada e pendente de execução no Figma |

Frames que não valem mais ficam no Figma até o usuário pedir para apagar: E02, E05 a E10 (substituídos pelas cópias "b"), F01c e G01b a G01e (propostas não escolhidas).

## 2. Registro R1 a R20 (revisões pedidas pelo design às specs)

Decididas nas rodadas 1 e 2 e confirmadas pelo usuário (Revisão 6 do acordo, 2026-12-02).

| R | O que muda | Frames | Spec |
|---|------------|--------|------|
| R1 a R3 | **PIN no fim, no aparelho** (revê a 96; ajusta 94, 97, 123 e 127 no aparelho). Leituras, devoluções e sobras formam uma lista, gravada de uma vez com um nome e um PIN. Nada é gravado antes, e é **tudo ou nada**: uma etiqueta recusada não deixa gravar nada, e a resposta diz qual. "Desfazer" vira "Remover". Fechar ou 60 s sem uso descarta a lista. Pede rota em lote no dispositivo. No app nada muda | A03, A10, A11, A12, A13, B01 | Operational 09; nota na Inventory 30 |
| R6 | **Cancelar OP com perda** usa as cinco causas da 105 (revê a 92) | C08 | Production 20 ✅ |
| R7 | **Código digitado** = código do lote + número da porção | A04 | Inventory 30 (nota de revisão) |
| R14 | Conferência e Resultado **mantêm** acuracidade, faltas, sobras, líquido, causa e alertas, e somam "sem leitura" e "sem diferença" | F01b, F02, F07 | Stock-Count 16 |
| R17 | **Leitura única na contagem** (completa a 110): uma rota por execução, sem `item_id`. A etiqueta entra no insumo dela e o deixa contado; insumo fora da contagem é recusado. Sem etiquetas, "Não há etiquetas" conclui o insumo | E02b, E05b a E10b | Stock-Count 15 (Revisão 2) ✅ |
| R18 | **Excluir um insumo** da contagem tira o "completa" | L02 | Stock-Count 16 |
| R19 | A Visão Geral mostra **Completa ou Parcial**, "Estornada" e a idade da última contagem completa (`last_complete_count_at`) | E01 | Stock-Count 18 |
| R4, R5, R8 a R13, R15, R16 e R20 | Ajustes só de tela das rodadas 1 e 2. Vão para as specs de frontend | Rodadas 1 e 2 (§4) | Specs de frontend (fase 4) |

> **Lacuna:** o texto de cada um de R4, R5, R8 a R13, R15, R16 e R20 se perdeu com o arquivo original. Os frames aprovados são a fonte: as specs de frontend descrevem o que está neles, e a revisão de cada número não precisa ser refeita.

## 3. Decisões de tela das rodadas 3 e 4

Para as specs de frontend (fase 4). Também entram como entradas do [`REVISOES-DAS-SPECS.md`](../archive/figma/REVISOES-DAS-SPECS.md) nessa fase.

- **G · Relatório e CMV.** O bloco "CMV da semana" do Relatório segue a G01f: cascata de cima para baixo, com os valores em coluna.
- **I · Estoque.**
  - I01: o cartão "Categorias ativas" (`active_categories`) entra no lugar do cartão sem dado na API.
  - I02: o custo do insumo mostra "média das entradas".
- **J · Movimentações.**
  - J01: os cartões seguem a API: Entradas no mês (`purchases_value`), Saídas no mês ("contagem, etiqueta e OP", `production_use_value`), Descartes no mês (`waste_value`) e Estornos (`reversals_count`).
  - J03: o filtro ganha o chip "Saída sem leitura", que é o consumo da contagem no semi-preparado. "Perda" é o mesmo tipo do Descarte, e o filtro Descarte traz os dois.
  - Os rótulos seguem o vocabulário do Figma em todas as telas, e o frontend traduz pelo tipo. Nota de revisão na Inventory 30: alinhar os textos de `label` do histórico do lote.
- **K · Vendas** (Sales 20; a tela é só do admin).
  - Não há baixa nem divergência, e K03 fica sem a coluna de custo unitário.
  - "Estornado" vira **"Cancelado"**, e o status da API continua `reversed`.
  - Cancelar pede só a justificativa, de 10 a 400 caracteres, sem senha.
  - O link antigo de Divergências leva a Vendas, e o aviso de saldo desatualizado (UI-14) sai do Estoque.
  - O botão "Cancelar lançamento" pode ficar no menu de três pontos no código.
  - Textos a trocar na Sales 21:
    - "gera baixa de estoque" vira "entra na comparação";
    - "Ignorado · não baixa" e a dica "A venda ainda baixa o estoque por esta ficha" saem do Pareamento;
    - "baixam mesmo assim" vira "contam mesmo assim".
- **L · Rotina de contagem** (Stock-Count 25).
  - "O que contar" ganha a opção "Todos os insumos" ou "Grupos". A prévia mostra quantos insumos entram hoje: os ativos e os inativos com saldo, calculados ao iniciar.
  - Acima de 1.000 insumos aparece o aviso, e iniciar devolve `COUNT_TOO_MANY_ITEMS`.
- **M · Produção** (Production 20; decisões 88, 89, 101, 125 e 140).
  - **Visão Geral:**
    - Quatro cartões: Ordens pendentes, Concluídas hoje, Vencem em 24 h e Vencidos com saldo. Sai "Canceladas hoje", e os dois cartões de alerta de hoje viram esses dois últimos.
    - Os dois cartões de validade ficam sempre na tela, com zero quando não há lote, e levam a Lotes e Validade com o filtro da situação.
    - A aba Separação sai.
  - **Validade a revisar** (só admin): uma faixa com "Ver detalhes" abre a gaveta M04, no padrão das pendências da contagem. Cada aviso mostra:
    - o lote e o código da OP;
    - a etiqueta lida;
    - "Lote vence" e "Etiqueta vence";
    - quem corrigiu a origem e quando;
    - "Ver lote →" e o botão **Marcar como visto**.

    O aviso marcado não volta. Ao marcar o último, a gaveta fecha e a faixa some. Se outro admin já marcou (`EXPIRY_ALERT_NOT_FOUND`), aparece "Este aviso já foi marcado como visto." e a lista recarrega.
  - **Nova Produção:**
    - A prévia tem só Insumo, Qtd. necessária e "Usar primeiro": até 3 lotes do semi-preparado, com código e data, e "—" no bruto.
    - Semi-preparado sem lote válido mostra "Nenhum lote válido" e não bloqueia a abertura.
    - Saem Saldo livre, Separado, Status estoque, "Estoque OK", "Atenção necessária", "Há insumos sem saldo livre suficiente.", `INSUFFICIENT_FREE_STOCK` e o selo "Insumos validados em estoque".
- **N · Menus por papel** (decisões 116, 118, 122, 126, 127, 138 e 140).
  - Admin e estoquista: o menu não muda.
  - Cozinheiro no app: sai Estoque, e Movimentações vira "Minhas movimentações". Pela URL, as duas telas levam a "Acesso negado". Compras continua no menu dele, como hoje.
  - Aparelho: o menu é o da A01.
  - A matriz N02 resume o que cada papel vê.

## 4. Frames

### Rodada 1 · Cozinha · A · Menu e Ler etiqueta no aparelho

Seção `1505:1190`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| A01 · Menu do aparelho e Produções (Aparelho · Light) | `1505:1191` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1505-1191 | Aprovado |
| A02 · Ler etiqueta — etapa 1, aguardando (Aparelho · Light) | `1506:1275` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1275 | Aprovado |
| A03 · Ler etiqueta — etapa 1, lista do lido (Aparelho · Light) | `1506:1348` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1348 | Aprovado |
| A04 · Ler etiqueta — etapa 1, digitar o código (Aparelho · Light) | `1506:1489` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1489 | Aprovado |
| A05 · Ler etiqueta — etapa 1, já lida agora (Aparelho · Light) | `1506:1628` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1628 | Aprovado |
| A06 · Ler etiqueta — já usada, devolver? (Aparelho · Light) | `1506:1764` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1764 | Aprovado |
| A07 · Ler etiqueta — lote inteiro, tirar (Aparelho · Light) | `1506:1803` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1803 | Aprovado |
| A08 · Ler etiqueta — lote inteiro, devolver (Aparelho · Light) | `1506:1898` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-1898 | Aprovado |
| A09 · Etiquetar sobra — quantidade (Aparelho · Light) | `1506:2109` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-2109 | Aprovado |
| A10 · Ler etiqueta — etapa final, responsável e PIN (Aparelho · Light) | `1505:1410` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1505-1410 | Aprovado |
| A11 · Ler etiqueta — etapa final, PIN incorreto (Aparelho · Light) | `1505:1505` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1505-1505 | Aprovado |
| A12 · Etiqueta da sobra — imprimir depois do PIN (Aparelho · Light) | `1506:2196` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-2196 | Aprovado |
| A13 · Ler etiqueta — devolvida de OP concluída, depois do PIN (Aparelho · Light) | `1506:2061` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-2061 | Aprovado |
| A14 · Ler etiqueta — vencida, descartar o lote (Aparelho · Light) | `1506:2004` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1506-2004 | Aprovado |

### Rodada 1 · Cozinha · B · Estados da leitura, perda e movimentações

Seção `1508:1562`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| B01 · Estados — recusas da leitura | `1508:1563` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-1563 | Aprovado |
| B02 · Estados — leitor e identificação | `1508:1709` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-1709 | Aprovado |
| B03 · Declarar perda — dados (Aparelho · Light) | `1508:1810` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-1810 | Aprovado |
| B04 · Declarar perda — escolher o insumo (Aparelho · Light) | `1508:1917` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-1917 | Aprovado |
| B05 · Declarar perda — responsável e PIN (Aparelho · Light) | `1508:1957` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-1957 | Aprovado |
| B06 · Declarar perda — corrigir ou cancelar (Aparelho · Light) | `1508:2052` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2052 | Aprovado |
| B07 · Declarar perda (App, qualquer papel · Light) | `1508:2164` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2164 | Aprovado |
| B08 · Estados — Declarar perda | `1508:2233` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2233 | Aprovado |
| B09 · Movimentações (Aparelho · Light) | `1508:2329` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2329 | Aprovado |
| B10 · Estados — Movimentações e Minhas movimentações | `1508:2608` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2608 | Aprovado |
| B11 · Minhas movimentações (App · Cozinheiro · Light) | `1508:2668` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1508-2668 | Aprovado |

### Rodada 1 · Cozinha · C · Detalhe da OP, concluir e cancelar

Seção `1511:1855`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| C01 · Detalhe da OP pendente (Aparelho · Light) | `1511:1856` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-1856 | Aprovado |
| C02 · Detalhe da OP pendente (App · todos os papéis · Light) | `1511:2114` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2114 | Aprovado |
| C03 · Ler etiqueta dentro da OP (Aparelho · Light) | `1511:2405` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2405 | Aprovado |
| C04 · Concluir produção — dados (Aparelho · Light) | `1511:2508` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2508 | Aprovado |
| C05 · Concluir produção — confira as etiquetas lidas (Aparelho · Light) | `1511:2598` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2598 | Aprovado |
| C06 · Concluir produção — nenhuma etiqueta lida (Aparelho · Light) | `1511:2699` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2699 | Aprovado |
| C07 · Cancelar produção — sem uso, com etiquetas lidas (Aparelho · Light) | `1511:2750` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2750 | Aprovado |
| C08 · Cancelar produção — houve perda (Aparelho · Light) | `1511:2836` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2836 | Aprovado |
| C09 · Detalhe da OP concluída — origem corrigida (App · Admin · Light) | `1511:2910` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-2910 | Aprovado |
| C10 · Detalhe da OP concluída (Aparelho e cozinheiro · Light) | `1511:3213` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-3213 | Aprovado |
| C11 · Estados — Detalhe da OP, concluir e cancelar | `1511:3441` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1511-3441 | Aprovado |

### Rodada 1 · Cozinha · D · Lotes, detalhe do lote, QR, leitura no app e menus

Seção `1513:2258`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| D01 · Lotes e Validade (Aparelho e cozinheiro · Light) | `1513:2259` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-2259 | Aprovado |
| D02 · Lotes e Validade (App · Admin e estoquista · Light) | `1513:2583` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-2583 | Aprovado |
| D03 · Detalhe do lote (Aparelho e cozinheiro · Light) | `1513:2950` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-2950 | Aprovado |
| D04 · Detalhe do lote inteiro (Aparelho e cozinheiro · Light) | `1513:3248` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-3248 | Aprovado |
| D05 · Detalhe do lote (App · Admin · Light) | `1513:3421` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-3421 | Aprovado |
| D06 · Devolver leitura pelo admin (App · Light) | `1513:3882` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-3882 | Aprovado |
| D07 · QR aberto pela câmera comum (Celular · Cozinheiro · Light) | `1513:3929` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-3929 | Aprovado |
| D08 · Ler etiqueta (Celular · App · Light) | `1513:4004` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-4004 | Aprovado |
| D09 · Ler etiqueta (App · computador · Light) | `1513:4084` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-4084 | Aprovado |
| D10 · Menus de três pontos das tabelas (abertos) | `1513:4168` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-4168 | Aprovado |
| D11 · Estados — Lotes, detalhe do lote, QR e devolução do admin | `1513:4415` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1513-4415 | Aprovado |

### Rodada 2 · Contagem · E · Visão Geral, Progresso e Medição

Seção `1527:2876`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| E01 · Visão Geral de Contagem (Admin · Light) | `1527:2877` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-2877 | Aprovado |
| E02 · Contagem — Progresso (Responsável · Cega · Light) | `1527:3296` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-3296 | Substituído pelo E02b (leitura única, R17) |
| E03 · Enviar contagem — o envio é o corte (Diálogo) | `1527:3618` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-3618 | Aprovado |
| E04 · Enviar contagem — itens pendentes (Diálogo) | `1527:3656` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-3656 | Aprovado |
| E05 · Medição — Contagem cega, com etiquetas e pote (Responsável · Light) | `1527:3698` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-3698 | Substituído pelo E05b (leitura única, R17) |
| E06 · Medição — Contagem aberta, com etiquetas que faltam (Responsável · Light) | `1527:4134` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4134 | Substituído pelo E06b (leitura única, R17) |
| E07 · Ler etiquetas da contagem (Diálogo) | `1527:4618` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4618 | Substituído pelo E07b (leitura única, R17) |
| E08 · Pesar o pote do lote inteiro (Diálogo) | `1527:4711` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4711 | Substituído pelo E08b (leitura única, R17) |
| E09 · Medição no celular (Responsável · Cega · Light) | `1527:4753` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4753 | Substituído pelo E09b (leitura única, R17) |
| E10 · Ler etiquetas da contagem no celular (Light) | `1527:4826` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4826 | Substituído pelo E10b (leitura única, R17) |
| E11 · Estados — Medição, etiquetas e pote | `1527:4912` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1527-4912 | Aprovado |
| E02b · Progresso — leitura única (cópia de E02 · Light) | `1533:5046` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-5046 | Aprovado (leitura única, R17) |
| E05b · Medição cega — leitura única (cópia de E05 · Light) | `1533:4110` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-4110 | Aprovado (leitura única, R17) |
| E06b · Medição aberta — leitura única (cópia de E06 · Light) | `1533:4554` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-4554 | Aprovado (leitura única, R17) |
| E07b · Ler etiquetas da contagem inteira (cópia de E07) | `1533:5346` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-5346 | Aprovado (leitura única, R17) |
| E08b · Ler etiquetas — pote pede o peso na leitura (cópia de E08) | `1533:5516` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-5516 | Aprovado (leitura única, R17) |
| E09b · Medição no celular — leitura única (cópia de E09) | `1533:5546` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-5546 | Aprovado (leitura única, R17) |
| E10b · Ler etiquetas no celular — contagem inteira (cópia de E10) | `1533:5628` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-5628 | Aprovado (leitura única, R17) |

### Rodada 2 · Contagem · F · Conferência, Validar e baixar, Resultado e estorno

Seção `1528:3480`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| F01 · Conferência — com pendências (Admin · Light) | `1528:3481` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-3481 | Base; a escolhida é a F01b |
| F01b · Conferência — insights no rodapé da tabela (escolhida · Admin · Light) | `1536:4546` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1536-4546 | Escolhida e aprovada |
| F01c · Conferência — insights como filtros rápidos (cópia de F01) | `1536:5044` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1536-5044 | Proposta não escolhida (fica no Figma) |
| F02 · Conferência — pendências resolvidas (Admin · Light) | `1528:4000` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4000 | Aprovado |
| F03 · Resolver sobra (Diálogo) | `1528:4520` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4520 | Aprovado |
| F04 · Etiqueta já usada achada na geladeira (Diálogo) | `1528:4593` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4593 | Aprovado |
| F05 · Validar e baixar (Diálogo) | `1528:4639` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4639 | Aprovado |
| F06 · Validar e baixar — apareceu pendência nova (Diálogo) | `1528:4686` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4686 | Aprovado |
| F07 · Resultado — estoque baixado (Admin · Light) | `1528:4716` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-4716 | Aprovado |
| F08 · Estornar contagem (Diálogo) | `1528:5194` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-5194 | Aprovado |
| F09 · Estorno recusado, com a lista (Diálogo) | `1528:5239` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-5239 | Aprovado |
| F10 · Resultado — contagem estornada (Admin · Light) | `1528:5285` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-5285 | Aprovado |
| F11 · Resultado — Estoquista (Somente leitura · Light) | `1528:5674` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-5674 | Aprovado |
| F12 · Estados — Conferência, Resultado e estorno | `1528:6000` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-6000 | Aprovado |
| F13 · Menus de três pontos (abertos) | `1528:6145` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1528-6145 | Aprovado |
| F14 · Pendências para resolver (Gaveta) | `1533:6895` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-6895 | Aprovado |
| F15 · Pendências resolvidas (Gaveta) | `1533:6974` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-6974 | Aprovado |
| F16 · Avisos da contagem (Gaveta) | `1533:7053` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1533-7053 | Aprovado |

### Rodada 3 · Gerência · G · Relatório da contagem e CMV por período

Seção `1539:4777`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| G01 · Relatório da contagem — semana fechada (Admin · Light) | `1539:4778` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-4778 | Aprovado em 2026-12-03; o bloco "CMV da semana" segue o G01f |
| G01f · Relatório da contagem — CMV em cascata de cima para baixo, valores em coluna (proposta · Admin · Light) | `1554:5983` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1554-5983 | Escolhida e aprovada em 2026-12-03 |
| G01b · Relatório da contagem — CMV em cascata (proposta · Admin · Light) | `1550:5525` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1550-5525 | Proposta não escolhida (fica no Figma) |
| G01c · Relatório da contagem — CMV como extrato (proposta · Admin · Light) | `1550:6155` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1550-6155 | Proposta não escolhida (fica no Figma) |
| G01d · Relatório da contagem — CMV em cascata invertida (proposta · Admin · Light) | `1551:5755` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1551-5755 | Proposta não escolhida (fica no Figma) |
| G01e · Relatório da contagem — CMV em cascata, da esquerda para a direita (proposta · Admin · Light) | `1553:5869` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1553-5869 | Proposta não escolhida (fica no Figma) |
| G02 · Relatório da contagem — parcial (Admin · Light) | `1539:5410` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-5410 | Aprovado em 2026-12-03 |
| G03 · CMV por período — semana, Exato (Admin · Light) | `1539:6011` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-6011 | Aprovado em 2026-12-03 |
| G04 · CMV por período — quinzena, Rateado (Admin · Light) | `1539:6352` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-6352 | Aprovado em 2026-12-03 |
| G05 · CMV por período — mês, Estimado e sem faturamento (Admin · Light) | `1539:6719` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-6719 | Aprovado em 2026-12-03 |
| G06 · Estados — Relatório e CMV por período | `1539:7111` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1539-7111 | Aprovado em 2026-12-03 |

### Rodada 3 · Gerência · H · Perdas declaradas (Movimentações)

Seção `1540:5245`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| H01 · Movimentações — Perdas declaradas (Admin · Light) | `1540:5246` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-5246 | Aprovado em 2026-12-03 |
| H02 · Movimentações — Perdas declaradas (Estoquista, sem valores · Light) | `1540:5675` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-5675 | Aprovado em 2026-12-03 |
| H03 · Corrigir perda depois da contagem validada (Admin · Diálogo) | `1540:6077` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-6077 | Aprovado em 2026-12-03 |
| H04 · Cancelar perda declarada (Diálogo) | `1540:6146` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-6146 | Aprovado em 2026-12-03 |
| H05 · Detalhe da perda declarada (Gaveta) | `1540:6176` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-6176 | Aprovado em 2026-12-03 |
| H06 · Estados e menus — Perdas declaradas | `1540:6228` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1540-6228 | Aprovado em 2026-12-03 |

### Rodada 4 · Ajustes · I · Estoque e Movimentações

Seção `1557:6097`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| I01 · Visão Geral de Estoque (Admin · Light) | `1557:6098` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1557-6098 | Aprovado em 2026-12-03 |
| I02 · Detalhe do insumo (Admin · Light) | `1557:6527` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1557-6527 | Aprovado em 2026-12-03 |
| J01 · Movimentações — só Entrada e os tipos novos (Admin · Light) | `1557:6793` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1557-6793 | Aprovado em 2026-12-03 |
| J02 · Nova Entrada com data do recebimento (Gaveta) | `1557:7265` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1557-7265 | Aprovado em 2026-12-03 |
| J03 · Tipos de movimentação e estados | `1557:7347` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1557-7347 | Aprovado em 2026-12-03 |

### Rodada 4 · Ajustes · K · Vendas

Seção `1619:6481`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| K01 · Vendas — sem baixa nem divergência (Admin · Light) | `1619:6482` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1619-6482 | Aprovado em 2026-12-03 |
| K02 · Conferência do lançamento — consumo esperado (Admin · Light) | `1621:6580` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1621-6580 | Aprovado em 2026-12-03 |
| K03 · Resultado do lançamento — sem baixa (Admin · Light) | `1623:6649` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1623-6649 | Aprovado em 2026-12-03 |
| K04 · Cancelar lançamento — só justificativa (Diálogo) | `1623:6968` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1623-6968 | Aprovado em 2026-12-03 |
| K05 · Vendas — situações, avisos e o que sai | `1626:6729` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1626-6729 | Aprovado em 2026-12-03 |

### Rodada 4 · Ajustes · L · Rotina de contagem

Seção `1628:6760`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| L01 · Rotina — Criar com "Todos os insumos" (Admin · Light) | `1628:6761` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1628-6761 | Aprovado em 2026-12-03 |
| L02 · Rotina — Detalhes de "Todos os insumos" (Admin · Light) | `1628:7232` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1628-7232 | Aprovado em 2026-12-03 |
| L03 · Rotina de todos — estados e erros | `1629:6860` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1629-6860 | Aprovado em 2026-12-03 |

### Rodada 4 · Ajustes · M · Produção

Seção `1636:6894`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| M01 · Visão Geral da Produção (App · Admin · Light) | `1636:6895` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1636-6895 | Aprovado em 2026-12-03 |
| M02 · Nova Produção sem reserva (App · todos os papéis · Light) | `1637:6995` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1637-6995 | Aprovado em 2026-12-03 |
| M03 · Produção — estados e erros | `1639:7060` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1639-7060 | Aprovado em 2026-12-03 |
| M04 · Validade a revisar (Gaveta · Admin) | `1644:7101` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1644-7101 | Aprovado em 2026-12-03 |

### Rodada 4 · Ajustes · N · Menus por papel

Seção `1650:7084`.

| Frame | `node-id` | Link | Situação |
|-------|-----------|------|----------|
| N01 · Menus por papel (App e aparelho · Light) | `1650:7085` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1650-7085 | Aprovado em 2026-12-03 |
| N02 · O que cada papel vê (matriz) | `1650:7429` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1650-7429 | Aprovado em 2026-12-03 |

### Rodada 5 · Correções da ADR-003 · CMV por ciclo, estorno da leitura e validação

Seção `1823:7192`, criada em **2026-12-06** e revisada na mesma data. Todos os frames são **cópias** dos originais com as correções das decisões 142 a 167 e das respostas Q1A, Q4C e Q5A. Os originais (G03, D06, D11, F01b, F05, F06, F14 e F15) ficam como estão até a aprovação. Situação de todos: **proposta, aguarda aprovação**.

| Frame | `node-id` | Link | Corrige | Situação |
|-------|-----------|------|---------|----------|
| G03a · CMV fechado por ciclo — tabela de ciclos, com banner âmbar da revisão por estorno (proposta A) | `1823:7193` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1823-7193 | G03 (142, 146, 148) | Proposta A. Ajustes do usuário mantidos |
| G03b · CMV fechado por ciclo — igual ao G03a, com barras por ciclo (proposta B) | `1829:7522` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1829-7522 | G03 (142, 146, 148) | Proposta B. Refeito a partir do G03a |
| D06c-3 · Estorno da leitura pelo admin — passo a passo | `1830:7608` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1830-7608 | D06 (148, 152) | **Escolhida pelo usuário** (as outras versões do D06 foram apagadas por ele) |
| D11n · Estados — Lotes, detalhe do lote, QR e estorno da leitura pelo admin | `1825:7341` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1825-7341 | D11 (148, 151, 152) | Proposta |
| F01n · Conferência — avisos empilhados, "6 pendências", diferença total, sem % e destaques maiores | `1826:7369` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1826-7369 | F01b (154, Q4C) | Não escolhida (cartões grandes; ficou no Figma) |
| F01o · Conferência — igual ao F01n, sem o campo Causa | `1831:7556` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1831-7556 | F01b (154, Q4C) | Obsoleta: a Causa saiu da alternativa escolhida |
| F14n · Pendências para resolver, com a classificação das não lidas (Gaveta) | `1833:7632` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1833-7632 | F14 (154, 155, Q4C, Q5A) | Substituída pelas alternativas A e B (o usuário não gostou do design) |
| F15n · Pendências resolvidas, com a classificação das não lidas (Gaveta) | `1833:7768` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1833-7768 | F15 (154, 155) | Proposta |
| F07n · Resultado — estoque baixado, sem Causa (Admin · Light) | `1850:7867` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1850-7867 | F07 (R14, decisão do usuário) | Proposta; só tirou a coluna Causa (o F11 do estoquista já não tinha) |
| F14n-A · Pendências para resolver — Resolver abre a classificação no próprio card (alternativa A) | `1841:7803` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1841-7803 | F14 (154, 155, Q4C, Q5A) | **Escolhida** pelo usuário |
| F14n-A2 · Resolução inline: sobra positiva (entrada ou manter o estoque) e etiqueta não encontrada (descartada ou saída sem leitura) | `1848:7854` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1848-7854 | F14 (154, 155, Q4C, 49) | Proposta, sobre a opção A |
| F14n-A3 · Resolução inline: diferença negativa (saída ou perda) | `1845:7997` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1845-7997 | F14 (154, 155, Q4C) | **Obsoleto**: diferença negativa não vira pendência (decisão do usuário) |
| D06c-3b · Estorno da leitura pelo admin — na conferência: a decisão é registrada e o lançamento sai na validação | `1845:8229` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1845-8229 | D06 (148, 152) | Proposta; usada na pendência da porção já usada |
| F05n-a · Validar e baixar — com pendências (Diálogo) | `1834:7647` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1834-7647 | F05 (154, Q4C) | Proposta |
| F05n-b · Validar e baixar — sem pendências, aguardando o aceite (Diálogo) | `1834:7739` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1834-7739 | F05 (154, Q4C) | Proposta |
| F05n-c · Validar e baixar — aceite marcado (Diálogo) | `1834:7824` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1834-7824 | F05 (154, Q4C) | Proposta |
| F01n-3 · Conferência com pendências — faixa de resumo (recriado a partir do F02n; Admin · Light) | `1853:7848` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1853-7848 | F01b (154, Q4C) | **Escolhida** (formato da faixa). O original `1837:8067` foi apagado no Figma; este foi recriado em 2026-12-06 |
| F02n · Conferência — pendências resolvidas, no formato do F01n-3 (Admin · Light) | `1843:7830` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1843-7830 | F02 (154) | Proposta; faixa das etiquetas concluída em verde, sem Causa |

**Rodada 5, segunda revisão (2026-12-06).** O usuário apagou as versões D06a, D06b, D06c e D06c-2 e ficou com a D06c-3 (passo a passo). Editou o modal de conclusão (F05n-a, b e c: por exemplo "histórico" no lugar de "trilha"), e as edições valem. O bloco de etiquetas não lidas e insumos sem diferença do F01n (cartões grandes) não agradou: as alternativas 2, 3 e 4 estão no Figma, e a escolha está pendente. O F02n refaz a F02 no padrão do F01n.

**Rodada 5, terceira revisão (2026-12-06).** O usuário escolheu a alternativa 2 do F01 (abas com contagens) e decidiu **tirar a coluna Causa** (o F01n-2 e o F02n não têm mais a coluna; o campo `causes` da validação e a R14 precisam de revisão formal antes da implementação). Pediu o F14n refeito, com as ações **Resolver** e **Pedir recontagem** (alternativas A e B). Pergunta em aberto: trocar "etiqueta não lida" por **"etiqueta não encontrada"**; os frames novos já usam o novo termo, e o modal de conclusão (F05n) do usuário ainda diz "Não lidas, classificadas".

**Rodada 5, quarta revisão (2026-12-06).** O usuário apagou os frames F01n-2 e F01n-4 e ficou com o **F01n-3** (faixa de resumo). O F02n foi refeito a partir dele. No F14n, escolheu a **opção A** (a classificação abre no próprio card). Pendente: o desenho de "Resolver" para o Queijo (abre o diálogo F03), para a etiqueta no prazo (classificação com uma opção) e para a porção já usada (diálogo de estorno sem contagem validada depois).

**Rodada 5, quinta revisão (2026-12-06).** Decisões do usuário (a confirmar com a análise de coerência pedida à sessão pai): "etiqueta **não encontrada**" no lugar de "não lida" (aplicado em todos os frames da seção); "**diferença**" no lugar de "sobra" na resolução; as opções de resolução ficam no próprio card, sem abrir modal de movimentações (diferença positiva: **entrada** com base no último preço; negativa: **saída** ou **perda**; etiqueta no prazo também pode ter **perda**); o estorno da leitura continua em modal; "os lançamentos só são feitos ao validar a contagem" (texto no rodapé da gaveta). Pendente de análise: "último preço" x custo médio, perda na contagem, e o estorno antes da validação (o livro muda e o insumo pode voltar como "movido").

**Rodada 5, sexta revisão (2026-12-06).** Respostas do usuário à análise da sessão pai: (1) a sobra entra pelo **custo médio** (decisão 87 mantida; sem "último preço"); (2) o termo ideal para a etiqueta fora do estoque físico é **"descartada"** (já usado em Movimentações e no CMV), no lugar de "perda"; (3) **só a sobra positiva** vira pendência, com **entrada ou manter o estoque atual** (a diferença negativa não vira pendência, porque criaria pendências para todo bruto usado em revenda e pratos; o F14n-A3 ficou obsoleto); (4) o **estorno da leitura é uma decisão registrada na pendência**, e o lançamento sai na validação; (5) a revisão da decisão 154 fica como "descartada ou saída sem leitura", com a vencida só como sugestão. Em aberto na sessão pai: o que "manter o estoque atual" grava, a lista de motivos do descarte e se o estorno registrado ainda pede senha.

**Rodada 5, sétima revisão (2026-12-06).** Respostas do usuário: (1) o descarte pede **justificativa** (campo no card); (2) o estorno da leitura continua em **modal, com senha** (D06c-3b); (3) "manter o estoque atual" **sem motivo**; (4) a coluna **Causa sai do Resultado** (F07n). A R14 (§2, linha 28) fica revista: Conferência e Resultado sem Causa. O F07n ainda traz "Líquido", os percentuais, os chips "sem leitura", "Sobra aceita" e o evento "Etiqueta devolvida pela contagem" do histórico, que já não valem nos frames novos (Q5A, decisões da rodada).

**Rodada 5, oitava revisão (2026-12-06).** Respostas do usuário: (1) a senha do estorno da leitura é **conferida na validação** (o modal só registra a decisão; o lançamento e a senha vão juntos na validação); (2) a sobra "mantida" **sem evento próprio** é **risco aceito**; (3) alinhar o F07n com a Conferência **fica para depois**. O rótulo "**Esperado**" virou "**Estoque atual**" em todos os frames da seção desta rodada. Os frames aprovados das rodadas 1 a 4 **não foram alterados** e ainda dizem "Esperado" (F01, F02, F07, F10, F11, F14, F15, F01b e F01c; E05, E06, E05b e E06b; G01 a G02; K01 a K03; C01 e C02; F16): a troca neles fica para o usuário confirmar.

**Rodada 5, nona revisão (2026-12-06): organização da seção por fluxo.** A seção `1823:7192` foi reorganizada em blocos, com passos numerados e setas: **1 · Conferência, pendências e validação** (passos 1 a 9: F01n-3, F14n-A2, D06c-3b, F15n, F02n, F05n-a, F05n-b, F05n-c e F07n), **2 · Estorno da leitura fora da conferência** (D06c-3 e D11n), **3 · CMV por ciclo** (G03a e G03b) e **Não escolhidos e substituídos** (F01n, F01o, F14n, F14n-A e F14n-A3, que ficam até o usuário apagar). Os frames F01n-3 (original) e F14n-B foram apagados pelo usuário; o passo 1 foi recriado (`1853:7848`) e o F14n-B não volta. Dois clones soltos de "Botão · Voltar" que sobraram na página foram removidos.

**Removido da rodada:** F06n (o aviso de pendência nova sai do fluxo, a pedido do usuário). O F06 original continua no Figma até o usuário pedir para apagar.

**Decisões desta rodada (a confirmar com a aprovação):**

- **G03a e G03b.** Sem "Exato", "Rateado", "Estimado", "Dia" e CMV %. O ciclo aparece como "CMV fechado", e o banner âmbar avisa a revisão por estorno (decisão 148). Os dados de exemplo são fictícios.
- **D06.** O título é "Estorno da leitura pelo admin". Com contagem validada depois da leitura, o estorno entra com a data de hoje e o ciclo fica "revisado em". A regra das 12 horas sai (inferência: não há devolução pela leitura, decisão 151).
- **F01n e F01o.** As etiquetas não lidas contam como pendências ("6 pendências": 3 pendências de antes e 3 a classificar). O F01o mostra a tabela sem a coluna Causa.
- **F14n e F15n.** Todos os cards seguem o mesmo padrão: ação principal em vermelho e secundária em branco; resolvido em verde, com "Desfazer". A classificação vale com um clique: o botão principal é a sugestão pela validade (vencida: perda por validade; demais: saída sem leitura). A decisão continua do validador (Q4C). O card da porção lida usa "Estornar leitura", e não "Devolver" (Q5A).
- **F05n.** O atestado de compras virou o checkbox de aceite no fim do diálogo, abaixo do aviso "A validação é definitiva". Com pendências, aparece o card de pendências e o aceite fica desabilitado. Sem pendências, não há card, só o resumo.

**Ainda não alterado** (aguardam as perguntas dos grupos 2 e 3): G01f (cascata sem vendas, com "ajustes"), G02, G04, G05 e G06, o card de devolução por origem na F14 e o F02 (conferência com pendências resolvidas). As telas de contagem (E01, E02b, E05b, E06b, E07b, F04) têm cópias no bloco 5 (grupo 3, abaixo).

### Rodada 5 · bloco 4 · Relatório da contagem (grupo 2, 2026-12-06)

Bloco "4 · Relatório da contagem (CMV fechado do ciclo)" da seção `1823:7192`, sem a numeração das outras rodadas. As alternativas que o usuário não escolheu (G01g-2 e G01g-3, G01h-A, B, B2 e C, G01i-2 e G01i-3) foram apagadas por ele. Os dados de exemplo são fictícios e fecham entre si: saldo inicial R$ 927,70 + compras R$ 80,00 − saldo final R$ 232,00 = CMV fechado R$ 775,70.

| Frame | `node-id` | Link | Corrige | Situação |
|-------|-----------|------|---------|----------|
| G01i-1 · Relatório do CMV fechado — anéis do estoque e da composição (Admin · Light) | `2064:1373` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2064-1373 | G01f e o G01i-1 anterior (D2, 85, 142, 146, 147) | **Vigente** desde 2026-12-13: substitui o G01i-1 anterior (`1867:7980`, escolhido em 2026-12-06, que não existe mais no arquivo). Specs: [Stock-Count 33](../../../specs/stock-count/completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (backend) e [Stock-Count 34](../../../specs/stock-count/completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) (tela) |
| G02n · Relatório da contagem parcial — aviso sem valor e consumo dos itens contados (Admin · Light) | `1871:7756` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1871-7756 | G02 (143, 146) | Proposta (3A), aguarda aprovação |
| G06n · Estados — Relatório do CMV fechado e CMV por período | `1874:7996` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1874-7996 | G06 (146, 147, 148, 145) | Proposta, textos a aprovar |

**Decisões do grupo 2 (respostas do usuário, 2026-12-06):**

- **Pergunta 1 (cascata): alternativa A, com "Ajustes".** A linha "Descartes" vira "Descartes e perdas". As linhas ficam em três grupos, cada um com subtotal: Consumo (Bruto contado e Semi que saiu), Perdas e ajustes (Descartes e perdas e Ajustes) e Abatimentos (Semi produzido e Sobras). Vermelho aumenta o CMV e verde o reduz (valor, sinal e barra). Os valores da composição ficam mais discretos (12 px, peso Medium).
- **Topo do card (pedido do usuário).** A equação do ciclo em quatro blocos (Saldo inicial + Compras − Saldo final = CMV fechado) e a barra proporcional "Valor de estoque": a barra inteira vale R$ 1.007,70 (saldo inicial + compras), com "Gasto no ciclo (CMV)" e "Em estoque (saldo final)" em R$ e %. Substitui o "Confere" do rodapé.
- **Pergunta 2 (abaixo da cascata): uma tabela só, "Consumo por insumo"**, com Saída, Valor e % do CMV (o rótulo "Semi" marca o semi-preparado) e a linha que fecha com a cascata. Saem os quatro cartões, "Bruto e revenda", "Semi-preparado" e "Devoluções por pessoa".
- **Pergunta 3 (parcial): alternativa A.** Aviso "Contagem parcial: não fecha ciclo", sem valor nem total no topo. A tabela de consumo dos itens contados tem Saída e Valor, sem a coluna de %.
- **G06n.** Saem os estados "Sem faturamento para comparar", "Dica ao passar o mouse num dia" e "Relatório sem vendas lançadas". "Nenhuma devolução" virou "Nenhum ciclo fechado no período". "Contagem estornada no meio" virou "Ciclo revisado por estorno". Entram "Contagem parcial" e "Ciclo incompleto (insumo sem medição)", este pela decisão 145.

**G01i-1 novo (`2064:1373`, 2026-12-13).** O cartão "CMV do ciclo" troca a barra "Valor de estoque" e a cascata (Consumo, Perdas e ajustes e Abatimentos, com a legenda Aumenta/Reduz) por dois anéis:
- **Anel do estoque do ciclo:** o total é saldo inicial + compras. Mostra CMV e saldo final, com as compras listradas no trecho final do anel.
- **Anel da composição do CMV:** Não explicado, Produção, Ajustes e Perdas. Vendas aparece com "–" (147).

A equação, a nota do custo médio e o "Consumo por insumo" continuam. A linha-ponte "Soma dos insumos…" não está no frame e sai do código (Q4-A da Stock-Count 34).

Textos trocados pelo usuário em 2026-12-13, ainda não aplicados no Figma: "CMV FECHADO" → "CMV TOTAL" e "COMPRAS · ENTRADA" → "COMPRAS" na equação; "Ficou" → "Estoque final" na legenda do anel do estoque.

**Ficam no Figma, desatualizados, até o usuário pedir para apagar:** G01, G01f e G02 (dizem "Exato", "31,1% do faturamento" e "Esperado"), G03, G04 e G05 (Exato, Rateado e Estimado; os G03a e G03b os substituem para o G03, e G04 e G05 ainda não têm substituto), G06 original e o bloco "Devoluções por pessoa".

**Pendências do grupo 2:** a Pergunta 1 mexe no contrato do relatório (componente "Ajustes", "Descartes e perdas", subtotais por grupo, saldo inicial, compras e saldo final no topo) e a Pergunta 2 tira da API o que vem de vendas e de devoluções. O usuário pediu para **não** consultar a sessão pai sobre isso nesta rodada.

### Rodada 5 · bloco 5 · Telas de contagem (grupo 3, 2026-12-06)

Bloco "5 · Telas de contagem (Visão Geral, Progresso, Medição e leitor de etiquetas)" da seção `1823:7192`, abaixo do bloco 4. São **cópias** dos frames da rodada 2; os originais (E01, E02b, E03, E04, E05b, E06b, E07b, E09b, E10b, E11 e F04) não foram alterados. Situação de todos: **proposta, aguarda aprovação**. Os dados de exemplo são fictícios.

| Frame | `node-id` | Link | Corrige | Situação |
|-------|-----------|------|---------|----------|
| E01n · Visão Geral de Contagem — "Fecha o ciclo", aviso do ciclo e data única (Admin · Light) | `1879:7854` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1879-7854 | E01 (142, 143, 146) | Proposta (1A) |
| E02n · Progresso — um passo (Continuar), dois contadores e leitura da contagem inteira (Responsável · Cega · Light) | `1880:7950` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1880-7950 | E02b (R17, D4) | Proposta (2A) |
| E03n · Enviar contagem — o envio é o corte do ciclo (Diálogo) | `1883:8217` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8217 | E03 (142, 144) | Proposta; só texto |
| E04n · Enviar contagem — itens pendentes e etiqueta não encontrada (Diálogo) | `1883:8249` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8249 | E04 (D1, D4) | Proposta; só texto |
| E05n · Medição cega — linha padrão, metadados recolhidos e leitura da contagem inteira (Responsável · Light) | `1881:8035` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1881-8035 | E05b (R17, D8) | Proposta (2A) |
| E06n · Medição aberta — linha padrão, "Estoque atual" e etiquetas que faltam (Responsável · Light) | `1881:8447` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1881-8447 | E06b (R17, D8) | Proposta (2A) |
| E07n · Ler etiquetas da contagem — só câmera (Estoquista · Light) | `1883:8283` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8283 | E07b (Q8A, 165) | Proposta (3A) |
| E07n-admin · Ler etiquetas da contagem — câmera e código digitado (Admin · Light) | `1883:8373` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8373 | E07b (Q8A, 165) | Proposta (3A); igual ao E07b, só renomeado |
| E09n · Medição no celular — leitura da contagem inteira (Responsável · Light) | `1883:8514` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8514 | E09b (R17) | Proposta; só texto |
| E10n · Ler etiquetas no celular — só câmera (Estoquista · Light) | `1883:8450` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8450 | E10b (Q8A, 165) | Proposta (3A) |
| F04n · Etiqueta já usada achada — só justificar (Diálogo) | `1883:8569` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8569 | F04 (Q5A, 151) | Proposta (3A) |
| E11n · Estados — Medição, etiquetas e pote (etiqueta não encontrada e já usada) | `1883:8616` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1883-8616 | E11 (D1, D4, Q5A) | Proposta; só dois textos |

**Decisões do grupo 3 (respostas do usuário, 2026-12-06):**

- **Pergunta 1 (Visão Geral): alternativa A, com a data única.** O aviso passa a "O ciclo da semana ainda não fechou: a última contagem completa foi há 8 dias". Os chips "Completa" e "Parcial" viram "Fecha o ciclo" e "Parcial · não fecha". Os 4 cartões e a tabela ficam. Na coluna Data, o texto pequeno de baixo diz a data de cada situação (Enviada, Iniciada, Validada, Cancelada), e "Corte" sai da coluna.
- **Pergunta 2 (Progresso e Medição): alternativa A, com os dois detalhes.**
  - Progresso: botão principal "Continuar em Laticínios" (próxima categoria pendente) e só dois contadores, "96 de 148 insumos contados" e "52 pendentes". "Excluídos" só aparece quando for maior que zero (não aparece no exemplo). "Ler etiquetas da contagem" fica no cabeçalho. Os cartões de categoria perdem o botão (o cartão inteiro é o alvo, com uma seta). O chip da categoria é "CONTADA" ou "FALTAM n", para não repetir "Completa/Parcial". A instrução diz que a etiqueta não encontrada é classificada pelo administrador na validação.
  - Medição: a ficha de 4 metadados vira uma linha com "Mostrar detalhes". Os chips das etiquetas lidas viram um resumo ("6 etiquetas lidas", "6 de 8 etiquetas lidas · faltam 2"), e só a etiqueta "já usada" continua como chip. O pote vira uma linha de peso igual às outras, e "Sem lote (só se houver)" virou "Quantidade sem etiqueta". Sai o "Salvo às 22:08" de cada linha. "Saldo esperado" virou "Estoque atual" (D8).
- **Pergunta 3 (leitor e F04): alternativa A.** O estoquista vê só a câmera, com "QR danificado ou ilegível? Chame o administrador para ler a etiqueta." O admin mantém "Digitar código". O F04n não oferece "Devolver pela contagem": só justifica, e a devolução fica no estorno da leitura (D06c-3b, com senha).

**Pendências do grupo 3 (decisão do usuário):**

- **Campo de justificativa do F04n.** O frame traz um campo "Justificativa" com o mínimo de 10 caracteres, por analogia com o descarte (D4). Não estava no F04 original e não foi decidido. Se não houver campo, o diálogo vira só uma confirmação.
- **"Corte" fora da Visão Geral.** O corte (primeiro envio, decisão 144) não aparece mais na coluna Data. Ele continua no diálogo de envio (E03n). Se o usuário quiser a data do corte na lista, volta como rótulo de uma segunda linha.
- **Conteúdo da aba "Digitar código" do admin.** O E07n-admin só mostra a aba. O conteúdo (código do lote mais número da porção) segue o A04 (R7) e não foi redesenhado.
- **Frames de origem.** Os originais continuam no Figma com os textos antigos até o usuário pedir para apagar. E08b (pote pede o peso) não precisou de mudança e vale como está.
- **Análise de coerência da sessão pai (2026-12-06, só leitura do código).** Coerente: o F04n com a Q5A, os contadores do Progresso com `ProgressOut` (`total`, `counted`, `pending` e `excluded` já existem) e as correções de E04 e E11 com a 154, a D4 e a Q5A. Dependem de aprovação do usuário:
  - **Chip "Fecha o ciclo".** A lista de contagens (`ExecutionListOut`) não expõe `completeness`, e não há campo "fecha o ciclo". Seria um campo novo (por exemplo `closes_cycle`), mudança de contrato. Falta confirmar se `complete` já segue a regra 150 (insumo inativo com saldo continua exigido). O aviso "a última contagem completa foi há N dias" usa `last_complete_count_at`, sem campo novo.
  - **Código digitado só para o admin.** A rota `GET /inventory/labels/by-code` já existe, mas não tem guarda de papel. Esconder a aba na tela não impede o estoquista de chamar a rota. Decidir entre guarda no backend (mudança de permissão) e só a tela.
  - **Specs concluídas que descrevem a aba para todos.** Stock-Count 19 (E07b, linhas 60 e 217) conflita com a Q8A e a 165 e precisa de revisão formal. As specs Components 08, Inventory 32, Production 09 e 10 e Operational 10 também citam a aba e não foram lidas por inteiro. O contador de etiquetas lidas sai do Progresso, e a tela de leitura mantém o contador dela (origem do número não verificada).

**Bloco 5, ajustes de 2026-12-06 (depois do grupo 3).**

- **Botão "Enviar contagem" no E02n.** Saiu do cabeçalho e foi para um rodapé no fim da tela ("Faltam 52 insumos para enviar a contagem." e o botão à direita), como nas outras telas. O cabeçalho ficou só com "Ler etiquetas da contagem" e o menu de três pontos.
- **Linha de insumo da Medição: o usuário escolheu a alternativa A** (cartão em duas faixas, com seções rotuladas). As alternativas B (tabela com colunas fixas) e C (pendentes primeiro, com legendas acima dos campos) foram apagadas por ele no Figma. O M-A fica na linha de baixo do bloco 5 (`y` 14816) como registro e é igual ao E05n.

| Frame | `node-id` | Link | Como separa as informações |
|-------|-----------|------|----------------------------|
| M-A · Medição — alternativa A: cartão em duas faixas, com seções rotuladas (**escolhida**) | `1888:8492` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=1888-8492 | Faixa de cima com nome, situação e total. Faixa de baixo com seções rotuladas: ETIQUETAS, SEM ETIQUETA (ou PESO DO CONTEÚDO) e MEDIÇÃO |

**Alternativa A aplicada (2026-12-06).** O E05n (`1881:8035`) e o E06n (`1881:8447`) receberam a lista de insumos em cartões de duas faixas (cabeçalho com nome, situação e total; corpo com seções ETIQUETAS, SEM ETIQUETA ou PESO DO CONTEÚDO e MEDIÇÃO). O E06n mantém "Estoque atual: …" sob o nome e "faltam N" no resumo das etiquetas. O E09n (`1883:8514`, celular) foi refeito com os mesmos cartões, com o rótulo de cada seção acima do conteúdo, mostrando os dois insumos pendentes. As linhas de baixo do bloco 5 desceram 450 px para abrir espaço (rótulos 9 a 12 em `y` 13504, frames em 13550).
