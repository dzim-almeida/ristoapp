# Acordo — `production` parte 3 (lotes, validade e etiquetas)

_Última atualização: 2026-11-03 · Status: **em discussão**. Premissas fechadas com o usuário em 2026-11-03; lote 1 em discussão._

Registra o planejamento da terceira fase do módulo de produção: cada OP concluída vira um lote com saldo e validade, o consumo do semi-preparado passa a respeitar a validade e a equipe imprime etiquetas sanitárias. As specs vão citar as decisões pelo número.

**Numeração:** continua a do [acordo das partes 1 e 2](../process/ACORDO.md) (decisões 1 a 38), para que "decisão N" nunca seja ambígua dentro do módulo. Este arquivo começa na **39**.

**Lotes de discussão** (pedido do usuário: cada ponto em separado, no mínimo três opções com recomendação, toda recomendação validada com o usuário):

| Lote | Tema | Situação |
|------|------|----------|
| 1 | Fundação: lote = OP, saldo por lote, "Sem lote", porcionamento e restante, rastreabilidade, dados existentes | Em discussão |
| 2 | Validade: modos de conservação, prazo na ficha, regra do menor prazo, ficha sem validade, situações do lote | — |
| 3 | Consumo e segurança: PVPS, baixa por QR ou código, recomendação de lote, vencido, descarte, estorno, reservas, papéis | — |
| 4 | Etiqueta e impressão: conteúdo (RDC 216), reimpressão e registro, tamanho, navegador, QR | — |
| 5 | Telas e specs: página de lotes, detalhe do lote, conclusão, OP, estoque, alertas, sobras do Figma, divisão em specs, branch | — |

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| [`RistoApp - Producao Parte 3 - Lotes Validade e Etiquetas.pdf`](./RistoApp%20-%20Producao%20Parte%203%20-%20Lotes%20Validade%20e%20Etiquetas.pdf) (2026-11-02) | Proposta: lote por OP com saldo próprio, "Sem lote", validade por modo de conservação com a regra do menor prazo, PVPS, vencido bloqueado, descarte, etiqueta 60×40 mm com QR, impressão pelo navegador, perguntas em aberto (§11) e fora da etapa (§12) |
| [`Escopo_Lotes_e_Validade_onlinenotepad.io.txt`](./Escopo_Lotes_e_Validade_onlinenotepad.io.txt) | Correções do usuário ao PDF: porções e restante, validade na ficha, modos de conservação como categorias com valores padrão, lotes no estoque, baixa por QR ou código digitado, recomendação de lote na produção, resumo e link do lote no detalhe da OP |
| Figma ([`figma/LINK.md`](./figma/LINK.md)) | `Concluir Produção - Versão Compacta` (`536-2`), `Pré-visualização das Etiquetas` (`537-2`), `Lotes e Validade` (`533-2`), `Detalhes do Lote #OP-2026-084` (`535-2`). Lidos pelos SVGs versionados renderizados no Chromium (`_shared/learn/2026-10-13-figma-screenshot-blocked-render-svg.md`) |
| [Acordo das partes 1 e 2](../process/ACORDO.md), [`SUMMARY.md` da produção](../process/SUMMARY.md), [`../../inventory/SUMMARY.md`](../../inventory/SUMMARY.md), [`../../transactions/SUMMARY.md`](../../transactions/SUMMARY.md), [`../../tech-spec/SUMMARY.md`](../../tech-spec/SUMMARY.md) | O que a produção, o estoque, as movimentações e as fichas já entregam |
| Código | `inventory/database/model.py` (`StockMovement`, `StockReservation`), `inventory/services/movements.py`, `production/database/model.py`, `recipes/database/model.py`, `frontend/package.json` |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A conclusão da OP grava numa transação uma Saída (`production_use`) por insumo, uma Entrada de produção (`production_output`) do semi-preparado e consome as reservas. A OP cancelada (sem uso ou com perda) não gera entrada | Production 02; [acordo 1–2](../process/ACORDO.md) §3 |
| F2 | O livro-razão já tem a coluna `lot_id` (UUID), vazia e sem FK, e `reference_id`/`reference_code` com a OP | `inventory/database/model.py` (`StockMovement`) |
| F3 | Linha nova no livro-razão só por `ledger.append`, com o insumo travado; `CHECK balance_after >= 0`; saldo pela última linha | `inventory/services/ledger.py`; Transactions 01 |
| F4 | A reserva é por **insumo** (`item_id`, quantidade na base, referência da OP), não por lote. Saldo livre = físico − reservas ativas | `StockReservation`; Inventory 14 |
| F5 | A ficha guarda rendimento (`yield_quantity`, `yield_unit`, `yield_base`) e `portions` (porções ou doses, > 0). A OP copia rendimento e composição na abertura | `recipes/database/model.py`; `production/database/model.py` |
| F6 | O semi-preparado ganha saldo por três caminhos: saldo inicial da sub-receita, Ajuste com `direction = increase` e Entrada de produção. Compra é proibida | decisão 28; `services/movements.py`; tech-spec decisão 9 |
| F7 | Lançamento gerado por OP não pode ser estornado; estorno manual é só do admin, com senha e justificativa, e refaz o custo médio | decisão 25; Transactions 04 |
| F8 | O cozinheiro abre, conclui e cancela OPs, mas não faz movimentação manual nem vê Movimentações, e não vê valores em R$ | decisões 11, 17 e 37; `InventoryWriterContext` |
| F9 | Custo médio móvel é o único critério de custo do estoque | `inventory` ADR-001 |
| F10 | Não há fuso horário por empresa; datas em UTC, mostradas no fuso do aparelho | [acordo 1–2](../process/ACORDO.md) F13 |
| F11 | O frontend não tem biblioteca de QR Code (só `@types/qrcode` nas devDependencies, sem o pacote) | `frontend/package.json` |
| F12 | O código da OP (`OP-AAAA-NNN`) é único por empresa e nunca reaproveitado | decisão 13 |

### 1.3. Divergências entre o PDF, o `.txt`, o Figma e o sistema

| # | Divergência | Lote |
|---|-------------|------|
| D1 | PDF: N potes iguais, a etiqueta traz a quantidade do lote. `.txt` e Figma (`536-2`, `537-2`, `535-2`): **porcionamento** com quantidade por porção, número de porções e um "Restante" com etiqueta própria que pode ir para outro preparo ("Porção 2 de 4") | 1 |
| D2 | PDF §12: escolher o lote pelo QR numa Saída fica fora. `.txt` (L6, E3, E4) e Figma (`535-2`): baixa pelo QR ou digitando o código; "Registrar Saída" no lote; "baixa pelo QR Code" no histórico | 3 |
| D3 | PDF: três modos de conservação fixos. `.txt` (L3): modos como categorias cadastráveis, com valores padrão | 2 |
| D4 | PDF: bloco "Lotes" no detalhe do insumo e cards na Visão Geral de Produção. Figma (`533-2`): página própria "Produções > Lotes e Validade" com cards. `.txt` (L5): lotes vistos no estoque | 5 |
| D5 | PDF: não trata. `.txt` (L7): recomendar o lote na tela de produção; a reserva é por insumo (F4) | 3 |
| D6 | Figma (`535-2`): "Registrar Saída" e "Ver em Movimentações" no lote, aberto pelo QR na cozinha. O cozinheiro não faz movimentação manual (F8) | 3 |
| D7 | Figma (`535-2`): tipo "Consumo em OP" no histórico do lote. A baixa da OP é Saída (`production_use`, decisão 23) | 3 |
| D8 | Sobras de design: "Buscar por nome ou e-mail...", "Exibindo 6 membros", ponto decimal ("9.5 L"), "Porção" × "Pote" | 5 |
| D9 | `.txt` (Detalhes 1): link e resumo do lote no detalhe da OP. PDF §8: lote, validade e lotes consumidos no detalhe da OP concluída | 5 |

---

## 2. Decisões

### A. Premissas (decisão do usuário em 2026-11-03)

| # | Decisão |
|---|---------|
| 39 | **Hierarquia de fontes:** o `.txt` vence o PDF nas regras de negócio (é a correção mais recente); o Figma vence no layout; divergência entre `.txt` e Figma é levada ao usuário. Mesma lógica da decisão 8. |
| 40 | **Norma sanitária: Anvisa, RDC 216/2004.** A etiqueta e as regras de validade seguem a norma federal; normas estaduais ou municipais não entram nesta fase. O conteúdo mínimo da etiqueta é conferido contra ela no lote 4. |
| 41 | **Fuso do aparelho, por enquanto** (F10): fabricação e validade gravadas em UTC e mostradas e impressas no fuso do aparelho. Fuso por empresa fica registrado como evolução (§7). |
| 42 | **Este acordo continua a numeração do acordo das partes 1 e 2** e fica em `docs/production/batch/ACORDO.md`. |

## 3. Consequências

_Preenchido conforme os lotes fecham._

## 4. Endpoints e códigos de erro

_Preenchido no lote 5._

## 5. Mapeamento das specs

_Preenchido no lote 5._

## 6. Pontos pendentes

| # | Ponto | Onde fecha |
|---|-------|------------|
| P1 | Lote = OP e código do lote | Lote 1 |
| P2 | Saldo por lote: onde e como é guardado | Lote 1 |
| P3 | Entradas sem OP ("Sem lote") | Lote 1 |
| P4 | Porcionamento e restante (D1) | Lote 1 |
| P5 | Rastreabilidade: quanto cada lançamento tirou de cada lote | Lote 1 |
| P6 | Saldo e OPs anteriores à fase 3 | Lote 1 |

## 7. Fora do escopo (registrado)

- Fuso horário por empresa (decisão 41).
- Normas sanitárias estaduais e municipais (decisão 40).
- Do PDF §12, salvo decisão em contrário nos lotes: PIN de liberação e trava de tolerância com bloqueio, lote de insumo bruto, congelar ou descongelar um lote depois de produzido, alérgenos e ingredientes na etiqueta, layout de etiqueta por restaurante, impressão Bluetooth direta.
