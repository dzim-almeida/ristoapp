# RistoApp · Módulo de Produção de Cozinha e Ordens de Produção (OP)

Oct 29, 2026

## 1. Objetivo, Escopo e Arquitetura Geral

O Módulo de Produção de Cozinha transforma matérias-primas do Estoque Seco (estoque bruto) em Subprodutos (pré-preparos / fichas intermediárias) no Estoque de Produção. A Ordem de Produção (OP) conecta a Ficha Técnica (BOM) ao Livro-Razão imutável (`stock_movements`) e apura o Custo Médio Móvel de cada subproduto produzido.

Nesta versão, o estoque é controlado por **saldo agregado por item, sem controle de lote**. Lotes, PVPS, validade, etiquetagem e PIN ficam registrados como evoluções futuras (seção 5).

### 1.1. Escopo de Aplicação

- **Exclusividade para Subprodutos:** a OP é aplicada apenas ao pré-preparo de Subprodutos (ex.: Molho de Tomate Base, Massa de Croqueta, Carne Desfiada). Pratos Finais do cardápio/PDV são vendidos diretamente no caixa e não geram OPs.
- **Ciclo de vida:** a OP tem dois estados no fluxo normal, PENDENTE e FINALIZADO, e um estado de exceção, CANCELADO.
- **Imutabilidade da OP (Zero Edição):** uma OP aberta não é editada. Erro de planejamento ou mudança de volume exige cancelar a OP e abrir uma nova.
- **Política de Zero Estorno Físico:** insumos retirados da despensa e levados à bancada nunca retornam ao Estoque Seco. Se o preparo for perdido após a retirada, o consumo é gravado como perda definitiva (`PERDA_CULPOSA`).
- **Separação lógica dos estoques:** Estoque Seco e Estoque de Produção são logicamente separados (o Estoque de Produção já está parcialmente implementado). A baixa de insumos e o crédito do subproduto são movimentações distintas no Livro-Razão, cada uma no seu estoque.

### 1.2. Fora do Escopo

- Abertura de OP para Pratos Finais do cardápio (vendas de balcão/PDV).
- Reversão física de insumos manipulados de volta às prateleiras do Estoque Seco.
- Rateio de custos indiretos (gás, água, energia ou mão de obra por minuto).
- Especificação de telas e interface da cozinha.
- Lotes, PVPS, validade sanitária, etiquetagem, PIN e trava de tolerância de rendimento (ver seção 5).

## 2. Ciclo de Vida da Ordem de Produção

A OP segue o fluxo PENDENTE → FINALIZADO. O estado CANCELADO é uma saída lateral a partir de PENDENTE, com dois caminhos distintos.

| Estado | Gatilho | Efeito no estoque |
| --- | --- | --- |
| PENDENTE | Abertura da OP | Reserva de saldo dos insumos; nenhum débito no Livro-Razão |
| FINALIZADO | Conclusão com rendimento real | Baixa dos insumos, liberação da reserva, crédito do subproduto |
| CANCELADO (sem uso) | Cancelamento antes da retirada dos insumos | Só libera a reserva; nenhuma movimentação |
| CANCELADO (perda) | Registro de perda após a retirada | Baixa definitiva dos insumos como `PERDA_CULPOSA` |

### 2.1. Estado PENDENTE (Abertura e Reserva de Saldo)

- **Abertura:** o operador seleciona uma ficha técnica do tipo SUBPRODUTO e informa o volume pretendido ou a quantidade de bateladas.
- **Reserva de saldo:** na criação, nenhum débito ocorre em `stock_movements`. O sistema apenas reserva, por insumo, a quantidade prevista pela ficha técnica.
- **Prevenção de concorrência entre bancadas:** a criação valida o saldo livre de cada insumo (saldo atual − quantidade reservada por OPs PENDENTES). Se o saldo livre for insuficiente, a criação da OP é bloqueada.
- **Inventário:** na contagem da despensa, o estoquista vê o saldo físico e o saldo reservado por OPs PENDENTES. Se a contagem física ficar abaixo da reserva sem OP PENDENTE que a explique, a diferença é tratada como divergência de almoxarifado.

### 2.2. Estado FINALIZADO (Conclusão e Efetivação no Livro-Razão)

- **Momento do débito:** o débito físico e financeiro dos insumos em `stock_movements` ocorre somente na confirmação da conclusão.
- **Dado informado:** o cozinheiro informa apenas o Rendimento Real Obtido (ex.: 10 kg).
- **Transação atômica:** em uma única transação, o servidor grava a baixa dos insumos no Estoque Seco, libera a reserva correspondente, credita o subproduto no Estoque de Produção e atualiza o Custo Médio Móvel do subproduto (seção 4).

### 2.3. Estado CANCELADO (Exceção)

O cancelamento tem duas ações separadas, porque o sistema não tem como saber sozinho se os insumos já foram retirados.

- **Cancelar (insumos não usados):** usado quando a OP é cancelada antes da retirada ou manuseio dos ingredientes, inclusive por mudança de planejamento. O sistema libera a reserva e não grava nenhuma movimentação financeira.
- **Registrar perda:** usado quando houve retirada, queima, contaminação ou erro de preparo. O cozinheiro seleciona a categoria do motivo (Queima, Contaminação, Erro de Pesagem) e digita uma justificativa de no mínimo 10 caracteres. O sistema converte a reserva em baixa definitiva no Livro-Razão na categoria `PERDA_CULPOSA`, vinculada ao usuário logado, sem devolução dos itens ao Estoque Seco.

## 3. Regras de Imutabilidade, Reserva e Perdas

### 3.1. Proibição de Edição

Uma OP criada em PENDENTE é imutável: não se altera a ficha técnica de destino, a quantidade de bateladas nem os insumos. Para ajustar o plano de produção:

1. Cancelar a OP atual pela ação **Cancelar (insumos não usados)**, com a justificativa (ex.: "Ajuste de quantidade no planejamento").
2. Abrir uma nova OP correta em PENDENTE.

### 3.2. Reserva de Saldo sem Lote

- A reserva é feita sobre o saldo agregado de cada insumo, sem vínculo com lote.
- Saldo livre = saldo atual − soma das quantidades reservadas pelas OPs PENDENTES.
- A reserva é liberada quando a OP é finalizada (convertida em baixa real) ou cancelada (liberada sem movimento, ou convertida em `PERDA_CULPOSA`).

### 3.3. Política de Zero Estorno Físico

Para garantir conformidade sanitária e evitar contaminação cruzada, insumos retirados do Estoque Seco para a bancada nunca retornam ao estoque físico. O consumo é registrado definitivamente como perda operacional no Livro-Razão, e o custo vai para a conta de perdas do restaurante.

### 3.4. Rastreabilidade de Autoria

Abertura, finalização e cancelamento de OPs não exigem autenticação extra. Cada movimentação registra o usuário logado que executou a ação.

## 4. Rendimento e Custeio do Subproduto

### 4.1. Variação Percentual de Rendimento

Na finalização, o sistema calcula e grava o desvio entre o rendimento real e o teórico da ficha técnica. O valor é apenas registrado para relatórios; nesta versão não bloqueia a finalização.

```latex
\Delta\% = \frac{\text{Rendimento Real Obtido} - \text{Rendimento Teórico}}{\text{Rendimento Teórico}} \times 100
```

### 4.2. Custo da Produção

O custo total dos insumos consumidos é transferido integralmente para o subproduto. Se houver redução de volume (ex.: evaporação no fogão), o custo por kg/litro absorve a perda.

```latex
\text{Custo Unitário da Produção} = \frac{\sum (\text{Qtd Debitada} \times \text{Custo Médio Móvel do Insumo})}{\text{Rendimento Real Obtido}}
```

### 4.3. Custo Médio Móvel do Subproduto

Sem lotes, o custo de cada produção entra no Custo Médio Móvel do item subproduto, ponderado pelo saldo já existente no Estoque de Produção.

```latex
\text{Novo CMM} = \frac{(\text{Saldo Anterior} \times \text{CMM Anterior}) + (\text{Rendimento Real Obtido} \times \text{Custo Unitário da Produção})}{\text{Saldo Anterior} + \text{Rendimento Real Obtido}}
```

## 5. Evoluções Futuras

Os itens abaixo constavam da especificação original e foram retirados desta implementação. Ficam registrados como necessidade futura.

| Evolução | O que contempla |
| --- | --- |
| Controle por lotes e PVPS | Reserva e baixa de insumos por lote seguindo PVPS (Primeiro a Vencer, Primeiro a Sair); cada OP finalizada gera um lote rastreável de subproduto. |
| Validade sanitária (ANVISA) | Cálculo da validade secundária pós-preparo do subproduto, para rastreabilidade sanitária. |
| Etiquetagem térmica | Fracionamento em recipientes na finalização e impressão de N etiquetas com código de lote e validade. |
| PIN de segurança | PIN individual de 4 dígitos para assinar cancelamentos com perda e finalizações com desvio crítico. |
| Trava de tolerância de rendimento | Bloqueio da finalização quando o desvio de rendimento ultrapassa a tolerância da ficha técnica, exigindo categoria do desvio, justificativa e PIN. |
| Especificação das telas | Painel de abertura, lista de OPs pendentes e modais de finalização e cancelamento. |
