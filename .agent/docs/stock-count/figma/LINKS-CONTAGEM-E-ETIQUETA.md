# Links dos frames no Figma — série da contagem e da etiqueta

Arquivo **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`), página **"RistoApp - Contagem e Etiqueta"** (`1504:1190`). As páginas originais não mudam. A seção `1504:1191` ("0 · Peças") guarda os ícones Lucide do projeto usados nos frames. Cada rodada tem uma ou mais seções, com frames de 1280 px na casca do app ou do aparelho.

> **Recriado em 2026-12-03 a partir do Figma.** O arquivo original da sessão de design não foi commitado e se perdeu. Os `node-id` vêm da página. O registro R1 a R20 (§2) foi refeito com o acordo (Revisão 6), o [progresso](../PROGRESSO-CONTAGEM-E-ETIQUETA.md) e as specs concluídas.

## 1. Situação por rodada

| Rodada | Seções | Frames | Situação |
|--------|--------|--------|----------|
| 1 · Cozinha | A a D | 47 | ✅ Aprovada |
| 2 · Contagem | E e F | 36 (inclui as cópias "b" da leitura única e duas propostas da Conferência) | ✅ Aprovada; vale a F01b e as cópias "b" (R17) |
| 3 · Gerência | G e H | 17 (12 telas e 5 propostas do bloco de CMV) | ✅ Aprovada em 2026-12-03; o bloco "CMV da semana" segue a G01f |
| 4 · Ajustes | I (com J), K, L, M e N | 19 | ✅ Aprovada em 2026-12-03, bloco a bloco |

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

Para as specs de frontend (fase 4). Também entram como entradas do [`REVISOES-DAS-SPECS.md`](./REVISOES-DAS-SPECS.md) nessa fase.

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
