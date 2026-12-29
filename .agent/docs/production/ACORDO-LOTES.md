# Acordo — `production` parte 3 (lotes, validade e etiquetas)

_Última atualização: 2026-11-05 · Status: **aprovado**. Premissas fechadas em 2026-11-03; lote 1 fechado em 2026-11-04 (recomendações aceitas, com os refinamentos P7 e P8); lote 2 fechado em 2026-11-04; lote 3a fechado em 2026-11-04 com a proposta de separação do usuário (decisões 59 a 66); lote 3b fechado em 2026-11-04 (decisões 67 a 73); lote 4 fechado em 2026-11-04 (decisões 74 a 79); devolução do separado fechada em 2026-11-04 (decisão 80); lote 5 fechado em 2026-11-04 (decisões 81 a 88). Previews validados em 2026-11-04 (decisão 84). Endpoints (§4) aprovados (decisão 89); roteiro em `specs/production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md`; as 15 specs escritas em 2026-11-04 (decisão 92) e aprovadas em 2026-11-05 (decisão 93)._

> **Revisão (2026-11-30), aprovada pelo usuário e não implementada:** pela [ADR-002 da Contagem](../stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) e pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md), a separação sai (decisões 59 a 64, 70 e 73), a etiqueta é lida para baixar e a sobra gera etiqueta a partir da leitura (decisão 80). Ver as decisões 94 a 101 e 120 a 125. O código segue o texto abaixo até a Inventory 30 e a 31.

Registra o planejamento da terceira fase do módulo de produção: cada OP concluída vira um lote com saldo e validade, o consumo do semi-preparado passa a respeitar a validade e a equipe imprime etiquetas sanitárias. As specs vão citar as decisões pelo número.

**Numeração:** continua a do [acordo das partes 1 e 2](ACORDO.md) (decisões 1 a 38), para que "decisão N" nunca seja ambígua dentro do módulo. Este arquivo começa na **39**.

**Lotes de discussão** (pedido do usuário: cada ponto em separado, no mínimo três opções com recomendação, toda recomendação validada com o usuário):

| Lote | Tema | Situação |
|------|------|----------|
| 1 | Fundação: lote = OP, saldo por lote, "Sem lote", porcionamento e restante, rastreabilidade, dados existentes | Fechado em 2026-11-04 |
| 2 | Validade: modos de conservação, prazo na ficha, regra do menor prazo, ficha sem validade, situações do lote | Fechado em 2026-11-04 |
| 3 | Consumo e segurança: PVPS, baixa por QR ou código, recomendação de lote, vencido, descarte, estorno, reservas, papéis | Fechado em 2026-11-04 (3a com a separação; 3b; devolução na decisão 80) |
| 4 | Etiqueta e impressão: conteúdo (RDC 216), reimpressão e registro, tamanho, navegador, QR | Fechado em 2026-11-04 |
| 5 | Telas e specs: página de lotes, detalhe do lote, conclusão, OP, estoque, alertas, sobras do Figma, divisão em specs, branch | Fechado em 2026-11-04 |

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| `RistoApp - Producao Parte 3 - Lotes Validade e Etiquetas.pdf` (2026-11-02; anexo removido do repositório em 2026-12-21) | Proposta: lote por OP com saldo próprio, "Sem lote", validade por modo de conservação com a regra do menor prazo, PVPS, vencido bloqueado, descarte, etiqueta 60×40 mm com QR, impressão pelo navegador, perguntas em aberto (§11) e fora da etapa (§12) |
| `Escopo_Lotes_e_Validade_onlinenotepad.io.txt` (anexo removido do repositório em 2026-12-21) | Correções do usuário ao PDF: porções e restante, validade na ficha, modos de conservação como categorias com valores padrão, lotes no estoque, baixa por QR ou código digitado, recomendação de lote na produção, resumo e link do lote no detalhe da OP |
| Figma ([`figma/LINKS.md`](./figma/LINKS.md)) | `Concluir Produção - Versão Compacta` (`536-2`), `Pré-visualização das Etiquetas` (`537-2`), `Lotes e Validade` (`533-2`), `Detalhes do Lote #OP-2026-084` (`535-2`). Lidos pelos SVGs versionados renderizados no Chromium (`_shared/learn/2026-10-13-figma-screenshot-blocked-render-svg.md`) |
| [Acordo das partes 1 e 2](ACORDO.md), [`SUMMARY.md` da produção](SUMMARY.md), [`../../inventory/SUMMARY.md`](../inventory/SUMMARY.md), [`../../transactions/SUMMARY.md`](../transactions/SUMMARY.md), [`../../tech-spec/SUMMARY.md`](../tech-spec/SUMMARY.md) | O que a produção, o estoque, as movimentações e as fichas já entregam |
| Código | `inventory/database/model.py` (`StockMovement`, `StockReservation`), `inventory/services/movements.py`, `production/database/model.py`, `recipes/database/model.py`, `frontend/package.json` |
| Proposta de separação do usuário (conversa, 2026-11-04) | Seção nova "Separação" no menu Produções, com a tabela dos insumos separados e o botão "Separar insumo" ao lado de "Nova Produção" (leitura do QR ou código com o prefixo do ano atual, editável); separado pode voltar ao não separado; consumo pelo PVPS com concorrência tratada; separado vencido não serve às OPs e tem perda por validade manual; controle de lotes e porções usadas; QR com lote, porção e quantidade; atalhos "todas" e 2, 5, 10; separado barrado para Saída e Ajuste manuais; recomendação de leitura depois de abrir a OP, coluna de separado na prévia da Nova Produção ("—" para insumo bruto) e botão de leitura acima da tabela de insumos da OP |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A conclusão da OP grava numa transação uma Saída (`production_use`) por insumo, uma Entrada de produção (`production_output`) do semi-preparado e consome as reservas. A OP cancelada (sem uso ou com perda) não gera entrada | Production 02; [acordo 1–2](ACORDO.md) §3 |
| F2 | O livro-razão já tem a coluna `lot_id` (UUID), vazia e sem FK, e `reference_id`/`reference_code` com a OP | `inventory/database/model.py` (`StockMovement`) |
| F3 | Linha nova no livro-razão só por `ledger.append`, com o insumo travado; `CHECK balance_after >= 0`; saldo pela última linha | `inventory/services/ledger.py`; Transactions 01 |
| F4 | A reserva é por **insumo** (`item_id`, quantidade na base, referência da OP), não por lote. Saldo livre = físico − reservas ativas | `StockReservation`; Inventory 14 |
| F5 | A ficha guarda rendimento (`yield_quantity`, `yield_unit`, `yield_base`) e `portions` (porções ou doses, > 0). A OP copia rendimento e composição na abertura | `recipes/database/model.py`; `production/database/model.py` |
| F6 | O semi-preparado ganha saldo por três caminhos: saldo inicial da sub-receita, Ajuste com `direction = increase` e Entrada de produção. Compra é proibida | decisão 28; `services/movements.py`; tech-spec decisão 9 |
| F7 | Lançamento gerado por OP não pode ser estornado; estorno manual é só do admin, com senha e justificativa, e refaz o custo médio | decisão 25; Transactions 04 |
| F8 | O cozinheiro abre, conclui e cancela OPs, mas não faz movimentação manual nem vê Movimentações, e não vê valores em R$ | decisões 11, 17 e 37; `InventoryWriterContext` |
| F9 | Custo médio móvel é o único critério de custo do estoque | `inventory` ADR-001 |
| F10 | Não há fuso horário por empresa; datas em UTC, mostradas no fuso do aparelho | [acordo 1–2](ACORDO.md) F13 |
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
| D10 | Proposta de separação (§1.1): o Figma não tem frame para a tela de Separação, o modal "Separar insumo" nem a seção "Lotes usados" da OP | 5 |

---

## 2. Decisões

### A. Premissas (decisão do usuário em 2026-11-03)

| # | Decisão |
|---|---------|
| 39 | **Hierarquia de fontes:** o `.txt` vence o PDF nas regras de negócio (é a correção mais recente); o Figma vence no layout; divergência entre `.txt` e Figma é levada ao usuário. Mesma lógica da decisão 8. |
| 40 | **Norma sanitária: Anvisa, RDC 216/2004.** A etiqueta e as regras de validade seguem a norma federal; normas estaduais ou municipais não entram nesta fase. O conteúdo mínimo da etiqueta é conferido contra ela no lote 4. |
| 41 | **Fuso do aparelho, por enquanto** (F10): fabricação e validade gravadas em UTC e mostradas e impressas no fuso do aparelho. Fuso por empresa fica registrado como evolução (§7). |
| 42 | **Este acordo continua a numeração do acordo das partes 1 e 2** e fica em `docs/production/ACORDO-LOTES.md`. |

### B. Fundação do lote (lote 1, recomendações aceitas pelo usuário em 2026-11-04)

Só OP concluída cria lote (F1). Lote com saldo zero fica no histórico como "Esgotado".

| # | Decisão |
|---|---------|
| 43 | **Lote = OP** (P1): cada OP concluída gera exatamente um lote, e o código do lote é o código da OP (`OP-2026-084`, F12). Descartados: código próprio do lote (mais um número no pote) e um lote por porção (multiplica registros sem ganho no PVPS). |
| 44 | **Saldo gravado no lote** (P2): tabela de lotes no `inventory` com quantidade inicial e saldo, atualizados na mesma transação do lançamento, com o insumo travado (F3). O banco barra saldo de lote negativo e a soma dos lotes acima do saldo do insumo. Descartados: saldo calculado só pelas alocações (fica mais lento com o histórico) e lote sem saldo (não se recupera depois, PDF §11.1). |
| 45 | **"Sem lote" derivado** (P3): saldo do insumo − soma dos saldos dos lotes, sem validade conhecida e sem registro próprio. Saldo inicial da sub-receita e Ajuste positivo caem nele. Descartados: Ajuste positivo criando lote com validade informada (adivinhação, PDF §11.3) e proibir o Ajuste positivo (o estoque descola do físico). Refinada pela decisão 49. |
| 46 | **Porção é dado do lote e da etiqueta, não saldo** (P4, D1): na conclusão, "Lote inteiro" (1 etiqueta com a quantidade toda) ou "Porcionar" (quantidade por porção, na unidade de controle ou numa menor da mesma grandeza, e número de porções; o que sobra vira a etiqueta "Restante"). O lote grava quantidade por porção, número de porções e restante; o saldo é um só, o do lote, e o restante pode ir para outra OP. Validações: porções × quantidade ≤ rendimento real; até 50 etiquetas; quantidade > 0 com até 3 casas. A porção **não** vem do campo `portions` da ficha (porção de serviço ≠ recipiente de guarda). **Revisada pela decisão 61:** a porção ganha situação (Guardada, Separada, Usada), ainda sem saldo próprio. Descartados: porção com saldo próprio (atrito na cozinha) e N potes iguais do PDF (contraria o `.txt` e o Figma). |
| 47 | **Tabela de alocação** (P5): uma linha por lançamento e por lote tocado, com a quantidade; o livro-razão continua com uma linha por ação (PDF §9). A saída do "Sem lote" também é registrada, para o estorno devolver ao lugar certo. A coluna `lot_id` do livro-razão (F2) é preenchida só na Entrada de produção. Descartados: uma linha do livro-razão por lote (quebra `MV-` e os cards) e só `lot_id` (sem rastro quando a ação toca vários lotes). Campos e índices nas decisões 50 e 51; medição no anexo A. |
| 48 | **Dados anteriores à fase 3 viram "Sem lote"** (P6): sem lotes retroativos, porque nenhuma OP antiga tem prazo ou modo gravado. Descartados: lotes retroativos sem validade (distribuição estimada) e com validade estimada (validade inventada, contraria a decisão 40). |
| 49 | **"Sem lote" sai primeiro, mas é tratado como pendência a regularizar** (P7, refina a 45). Problemas que motivaram: não tem pote identificável nem validade, acumula as diferenças de contagem (saldo fantasma) e, com baixa automática, o registro descola do pote real. Regras: **(1)** na recomendação de lote ele aparece separado, como "Sem lote · sem etiqueta do sistema"; **(2)** o Ajuste positivo de semi-preparado pode indicar o lote em que a diferença foi achada (padrão: "Sem lote"), sem pedir validade, porque o lote já tem a dele; **(3)** alerta "Saldo sem lote" na página de lotes; **(4)** o Ajuste positivo para o "Sem lote" avisa que alimento preparado sem identificação deve ser etiquetado ou descartado (RDC 216, decisão 40). O descolamento entre registro e pote fecha no lote 3, com a baixa pelo QR ou pelo código do lote. **Refinada pelas decisões 59 e 63:** na OP, o consumo é só do separado; o "Sem lote" entra nele pela separação sem QR. Descartados: "Sem lote" primeiro como um lote qualquer (problemas ficam), por último (estoque da virada envelhece parado) e bloqueado (a cozinha não usa o saldo da virada). |
| 50 | **Tabela de alocação com índices mínimos** (P8.1, refina a 47). Campos: `id`, `company_id`, `movement_id` (FK do livro-razão), `lot_id` (FK de lotes, nulo = "Sem lote"), `quantity` (decimal na base, com sinal: + entra, − sai, ≠ 0) e `created_at`. Somente inserção, como o livro-razão. Invariantes conferidas em teste: saldo do lote = soma das alocações dele; soma das alocações de um lançamento = quantidade do lançamento. Índices: chave primária, (lote, data) parcial onde `lot_id` não é nulo e (lançamento); nos lotes, (empresa, insumo, validade) parcial onde saldo > 0 e (empresa, validade). O índice (empresa, data) das alocações entra com o primeiro relatório que precisar dele. Descartados: criar já o (empresa, data) (+14% de espaço sem uso) e particionar por ano (complexidade sem necessidade; reavaliar perto de 100 milhões de linhas). |
| 51 | **Linhas do "Sem lote" gravadas** (P8.2), com `lot_id` nulo: auditável e necessária para a invariante da decisão 50. Descartados: deduzir pela diferença (erro vira "Sem lote" em silêncio) e coluna nova no livro-razão (muda o formato por um caso que tende a zero). |

### C. Validade (lote 2, recomendações aceitas pelo usuário em 2026-11-04)

A validade é calculada pelo relógio do servidor no instante da conclusão; ninguém digita fabricação nem validade (decisões 40 e 41).

| # | Decisão |
|---|---------|
| 52 | **Modos de conservação cadastráveis por empresa** (P9, `.txt` L3), como as categorias: cadastro só do admin, com nome, faixa de temperatura impressa na etiqueta, prazo padrão (sugestão para a ficha) e **teto de prazo opcional** (P9.2): a ficha não aceita prazo acima do teto do modo; o admin edita o teto e a mudança fica registrada. **Até 10 modos ativos** por empresa; inativos não contam (P9.1). Inativar não afeta fichas, OPs e lotes que já usam o modo; o lote grava cópia do nome e da faixa. **Sugeridos, inseridos num clique (decisão do usuário): só os 3 principais**, com os tetos da RDC 216: Refrigerado (até 4 °C), teto de 5 dias (item 4.8.17); Congelado (−18 °C ou menos), sem teto na norma; Quente (acima de 60 °C), teto de 6 horas (item 4.8.15). O "Refrigerado (0 a 5 °C)" do PDF e do Figma vira "até 4 °C" (a norma só garante os 5 dias até 4 °C); "Ambiente" deixa de ser sugerido e pode ser cadastrado à mão. Os tetos devem ser confirmados pelo responsável técnico do restaurante (§6). Descartados: três modos fixos (não cobre Quente e sous-vide; contraria o `.txt`), fixos mais extras (duas regras de modo), sem limite de modos (seletor longo no tablet), 5 modos (corta buffet e sous-vide), sem teto (aceita prazos fora da norma) e teto travado (engessado). |
| 53 | **Prazo na ficha, por modo** (P10, `.txt` L2): a sub-receita ganha o bloco "Validade" com os modos que aceita (1 ou mais, cada modo uma vez), cada um com prazo inteiro em **horas ou dias**, de 1 hora a 365 dias. Ao adicionar um modo, o prazo padrão dele vem preenchido e pode ser editado. O primeiro da lista vem marcado na conclusão. Descartados: prazo só no modo (preparos diferentes duram tempos diferentes) e prazo único sem modo (não serve para quem congela, PDF §11.4). |
| 54 | **Regra do menor prazo** (P11, PDF §4.2): validade = o menor entre "conclusão + prazo do modo escolhido" e a validade mais curta entre os lotes de semi-preparado consumidos pela OP. Insumo bruto não entra (não tem lote). Se a OP consumiu "Sem lote", vale só o prazo do modo, o lote ganha a marca **"Origem sem lote"** e o diálogo de conclusão avisa. A tela mostra o selo "Menor prazo" e qual insumo limitou. Descartados: sem herança (risco sanitário) e antecipação manual pelo operador (pode entrar depois). |
| 55 | **Prazos copiados na abertura** (P12): a OP copia todos os modos e prazos da ficha, como a composição e o rendimento; editar a ficha não muda OP pendente. Descartados: ler na conclusão (a OP mudaria depois de aberta) e copiar com aviso de mudança (mais uma decisão para o cozinheiro). |
| 56 | **Ficha sem validade bloqueia a abertura** (P13, só sub-receita): sub-receita nova ou editada só salva com pelo menos 1 modo; as existentes ganham o selo **"Sem validade"** na lista e no detalhe; na Nova Produção a ficha aparece bloqueada com "Cadastre a validade na ficha técnica (admin ou estoquista)" e a API recusa a abertura. Consequência aceita: editar qualquer campo de uma ficha antiga exige cadastrar a validade junto. Descartados: bloquear só na conclusão (OP presa com reserva) e lote "Validade não definida" (contraria a decisão 40). |
| 57 | **OPs pendentes na virada copiam os prazos na conclusão** (P14): só para as OPs abertas antes desta fase, a conclusão copia os prazos atuais da ficha (uma vez, registrado na OP); se a ficha ainda não tiver validade, a conclusão é recusada com o aviso para cadastrar. Descartados: cancelar na migração (contraria a decisão 18) e concluir para o "Sem lote" (produção nova sem validade). |
| 58 | **Situações do lote calculadas na leitura, "vence em breve" com 24 h fixas** (P15, PDF §11.6): Válido · Vence em breve (menos de 24 h) · Vencido · Esgotado; com mais de uma, vale a primeira de Esgotado (saldo zero), Vencido, Vence em breve, Válido. Sem rotina agendada. Preparo com prazo de até 24 h já nasce "Vence em breve". Descartados: fração do prazo (difícil de explicar) e limite configurável por empresa (sem pedido concreto). |

### D. Separação e consumo (lote 3a, proposta do usuário com as recomendações aceitas em 2026-11-04)

Motivo (decisão do usuário): o sistema não tem como deduzir qual pote saiu da geladeira para a produção; só a leitura do QR ou do código fecha esse buraco. A proposta substitui as perguntas P25 a P29 e ajusta P16 a P18.

| # | Decisão |
|---|---------|
| 59 | **Estoque Separado** (K1): o saldo de cada lote fica em duas partes, **Guardado** (na geladeira, sem leitura) e **Separado** (lido pelo QR ou pelo código, pronto para a produção). O separado é geral, sem OP de destino. Separar e devolver ao guardado **não lançam no livro-razão** (o saldo do insumo não muda) e ficam registrados com o autor. **A OP só conclui se o separado válido de cada insumo semi-preparado cobrir o necessário**; o botão "Concluir produção" fica desabilitado e a API recusa. A OP consome o separado pelo PVPS (validade, depois produção mais antiga), com o insumo travado (F3); entre OPs, leva quem concluir primeiro, e a falta aparece como "faltam 2 L separados", com o botão rápido de leitura. Insumo bruto não muda. Descartados: separado com destino opcional (duas regras) e separação sempre por OP (contraria a tela única de Separação). |
| 60 | **Tela de Separação e integrações:** seção nova "Separação" no menu Produções, com a tabela dos separados (insumo, lote, porções, quantidade, validade e situação, autor) e a cobertura por insumo ("Separado 2 L · Pedido pelas OPs pendentes 4 L") com o guia "use primeiro: OP-2026-079" (K7). Botão **"Separar insumo"** ao lado de "Nova Produção", com modal de leitura do QR ou de digitação do código; o prefixo vem com o **ano atual e pode ser editado** (P29, decisão do usuário). Atalhos (K5): em lote porcionado, **porções**; em lote inteiro ou "Sem lote", **quantidade**; só aparecem os que cabem no disponível, e "Todas" ou "Tudo" sempre aparece. Na OP: recomendação de leitura depois da abertura, botão de ler ou digitar acima da tabela de insumos e a coluna **"Separado"** na prévia da Nova Produção ("—" para insumo bruto). O leitor é um componente compartilhado (P17). Descartados: a recomendação só informativa (P18) e a leitura só no diálogo de conclusão (P26). |
| 61 | **Porção com situação, sem saldo próprio** (K2, revisa a 46): cada porção (e o "Restante") fica **Guardada** ou **Separada**; ler de novo uma porção separada é recusado ("Porção 2 de 4 já separada em 04/11 10:12 por Ana"); a quantidade separada entra no separado do lote e a OP consome por quantidade; quando o separado do lote zera, as porções separadas aparecem como **Usadas**; devolver volta a porção para Guardada. Uma porção usada pela metade aparece no lote ("0,5 L restante no separado"). **Revisada pela decisão 80:** a porção ganha as situações "Substituída" e "Etiqueta pendente", e a sobra de porção usada em parte vira porção nova. Descartados: porção com saldo próprio (atrito, já descartada na 46) e sem controle (não atende o pedido). |
| 62 | **Movimentações manuais só tocam o guardado** (K3, revisa a decisão 5 do [acordo 1–2](ACORDO.md)): Saída, Ajuste negativo e Perda de Movimentações só tiram do guardado; acima disso, recusa com "2 L separados; devolva ou registre a perda na tela de Separação". **Saldo livre para Saída** = guardado válido − (reservas − separado válido), sem ficar negativo, para o separado não contar duas vezes contra as reservas. Descartados: barrar só a Saída (uma Perda manual tiraria do separado sem a Separação saber) e barrar também a perda pela tabela (vencido preso). |
| 63 | **"Separar saldo sem lote"** (K4): opção do modal "Separar insumo" para o "Sem lote", com a quantidade digitada e sem QR, registrada; o lote que a OP gerar com ele ganha a marca "Origem sem lote" (decisão 54). Descartados: não separar o "Sem lote" (trava a virada) e regularizar antes com validade informada (descartado na 45). |
| 64 | **Papéis e perda por validade no separado** (K6): todos os papéis separam e devolvem. O separado que vence fica bloqueado para as OPs e continua na tabela até alguém declarar a perda: ação na tabela, **só de separado vencido**, com motivo fixo "Validade vencida", **nunca automática**, com o autor gravado; para o cozinheiro é a única Perda permitida. Descartados: perda só para admin e estoquista (vencido parado na bancada) e perda livre pela tabela (Perda geral para o cozinheiro). |
| 65 | **QR com link e os dados da porção** (K8): `https://…/l/OP-2026-084?p=2&q=2L` (forma final no lote 4). A câmera de qualquer celular abre a página do lote (PDF §7.3), só com login e só da própria empresa; o leitor do app lê lote, porção e quantidade. O servidor confere lote e porção no banco e usa a quantidade gravada, nunca a do QR. Descartados: texto puro (o celular não abre o lote) e só o lote (sem a porção). |
| 66 | **Ordem automática sobre o guardado** (P16): em Movimentações, Saída tira do "Sem lote" e depois do lote válido que vence antes (vencido nunca; sem saldo válido, recusa com "2 kg vencidos; descarte antes de usar"); Perda e Ajuste negativo tiram primeiro dos vencidos, depois na mesma ordem da Saída; empate de validade, o produzido antes sai antes. Na OP vale a decisão 59 (PVPS entre os separados). Descartados: mesma ordem para tudo (Perda de vencido baixaria do lote bom) e sem ordem automática (atrito). |

### E. Vencido, reservas, estorno e permissões (lote 3b, recomendações aceitas pelo usuário em 2026-11-04)

| # | Decisão |
|---|---------|
| 67 | **Sem Saída manual para o cozinheiro** (P19, D6): a Separação cobre o uso na produção; o consumo no serviço continua como Saída de admin e estoquista (decisão 37 intacta) e fica para o futuro módulo de vendas e CMV. Descartados: Saída restrita por lote (permissão a mais para um caso que o módulo de vendas cobre) e "Usar no serviço" pela Separação (contraria a decisão 59). |
| 68 | **Lote opcional na Saída manual** (P30): o campo "Lote" aceita o QR ou o código (leitor da decisão 60); informado, a Saída tira daquele lote, só do guardado, e avisa quando há lote que vence antes; sem lote, vale a decisão 66. Lote vencido ou esgotado não pode ser escolhido. Descartados: só automático (registro descola no serviço) e obrigatório (trava quem não tem a etiqueta). |
| 69 | **Vencido guardado bloqueado e "Descartar lote"** (P20): o vencido guardado não pode ser separado nem sair por Saída; sai por Perda ou Ajuste em Movimentações (admin e estoquista) ou por **"Descartar lote"**, na página do lote e em Lotes e Validade: Perda "Validade vencida" de todo o saldo vencido do lote (guardado e separado), com confirmação, nunca automática, para todos os papéis, com as restrições da decisão 64. Lote válido não se descarta por ali. Descartados: descarte só de admin e estoquista (diverge da 64) e automático (contraria a regra do usuário). |
| 70 | **Vencido fora do saldo livre** (P21, PDF §6): na abertura, só o saldo válido conta como livre; o físico mostra o vencido até o descarte. Se o separado ou o guardado vence com a OP pendente, a reserva continua e a conclusão é recusada ("faltam 2 L separados válidos"). Nada automático (decisão 18). Descartados: o vencimento cancelar a reserva (contraria a 18) e o vencido contar no livre até o descarte (falta só na conclusão). |
| 71 | **Estorno devolve aos mesmos lotes, no guardado** (P22): estorno de Saída, Perda ou Ajuste devolve pelas alocações, sempre ao guardado, mesmo de lote vencido; lote esgotado volta a ter saldo; estorno de Ajuste positivo tira de onde entrou ("Sem lote" ou o lote indicado, decisão 49). A situação das porções não volta. Descartados: devolver ao "Sem lote" (perde a validade) e ao lote do PVPS atual (lugar errado). |
| 72 | **Rótulo "Consumo em OP"** (P23, D7): a Saída com origem de produção aparece como "Consumo em OP" no histórico do lote e em Movimentações, sem tipo novo no banco; o filtro "Tipo: Saída" continua incluindo essas linhas. Descartados: tipo novo no livro-razão (sem ganho de regra) e manter "Saída" (diverge do Figma). |
| 73 | **Perda culposa da OP: separado primeiro** (P31, refina a decisão 16): o semi-preparado sai primeiro do separado (PVPS entre os separados, inclusive vencido) e o que faltar sai do guardado pela ordem de perda (decisão 66). O cancelamento sem uso não mexe no separado. Descartados: exigir separação para registrar a perda (trava um fato físico) e só do guardado (separado fantasma). |

### F. Etiqueta e impressão (lote 4, recomendações aceitas pelo usuário em 2026-11-04)

A etiqueta usa sempre as datas gravadas no lote (reimprimir não renova a validade) e o fuso do aparelho (decisão 41).

| # | Decisão |
|---|---------|
| 74 | **Conteúdo pelo Figma** (P35, `537-2`): nome e quantidade da porção ("MOLHO DE TOMATE BASE - 2 L"), lote, "Porção 2 de 4" ou "Restante", fabricação, **validade em destaque**, modo e faixa ("Refrigerado (até 4 °C)"), responsável, quantidade do lote, nome fantasia da empresa (`companies.trade_name`) e QR; datas em `DD/MM/AA HH:mm`. Cumpre o mínimo da RDC 216 (nome, data de preparo e validade). Corrige o PDF §7.2: com o porcionamento (decisão 46), a etiqueta mostra a quantidade da porção e a do lote. Descartados: só o mínimo da norma (perde modo, responsável e porção) e ingredientes e alérgenos (a ficha não tem; PDF §12). |
| 75 | **60×40 mm fixo** (P36, PDF §11.8): uma etiqueta por página. Folha A4 de etiquetas adesivas registrada como evolução (§7). Descartados nesta fase: 60×40 e A4 (dois layouts) e tamanho configurável (contraria o layout fixo do PDF §12). |
| 76 | **Impressão pelo navegador, com prévia** (P37, PDF §7.5): ao concluir, a prévia do `537-2` ("Imprimir N etiquetas" e "Imprimir depois"); impressão pelo diálogo do navegador (que também gera PDF). Reimpressão pelo detalhe do lote (tabela "Etiquetas" do `535-2`, por etiqueta ou "Imprimir todas"), pelo detalhe da OP e pelo bloco de lotes do insumo. Descartados: botão de PDF próprio (o navegador já gera) e Bluetooth direto (PDF §12). |
| 77 | **Registro e bloqueio da impressão** (P38, PDF §7.4): cada "Imprimir" grava quem, quando e quais etiquetas ("última impressão · usuário · N impressões"); registra o pedido, porque o navegador não informa se a impressora imprimiu. Não imprime lote vencido, lote esgotado nem porção "Usada" ou "Substituída". **Revisada pela decisão 80:** registra também a impressão das etiquetas de sobra. Descartados: só avisar (permite reetiquetar vencido) e reimpressão só do admin (trava a cozinha). |
| 78 | **Bibliotecas de QR** (P39): gerar com `qrcode` (os tipos `@types/qrcode` já estão no projeto); ler pela câmera com o detector nativo do navegador quando existir e uma biblioteca de leitura como alternativa (candidatas `@zxing/browser` e `qr-scanner`; versão, licença e manutenção conferidas na spec, instalação com confirmação do usuário, `AGENT.md` §6.2). A câmera exige HTTPS e a permissão do usuário; sem câmera, vale a digitação (decisão 60). Descartados: componente pronto com interface própria (conflita com os componentes do sistema) e só o detector nativo (não lê no iPad nem no Safari). |
| 79 | **Link do QR com o id do lote** (P40, fecha a forma da decisão 65, ponto de segurança): `…/l/{id-do-lote}?p=2&q=2L`. O id é único no sistema e impossível de adivinhar; outra empresa recebe "não encontrado". A página do lote (`535-2`) abre só com login, e só da própria empresa; o código legível (`OP-2026-084`) fica impresso ao lado do QR para a digitação. Descartados: código da OP com a empresa (expõe e permite adivinhar) e só o código da OP (**perigoso**: o código se repete entre empresas, F12, e abriria o lote de outra empresa com o mesmo número). |

### G. Devolução do separado (P34, proposta do usuário com a recomendação aceita em 2026-11-04)

| # | Decisão |
|---|---------|
| 80 | **Devolução ao guardado, com etiqueta nova na sobra** (P34, refina as decisões 59 e 61). Devolve por porção (lote porcionado) ou por quantidade (lote inteiro ou "Sem lote"), com os atalhos da decisão 60. **Porção intacta** volta a "Guardada" sem etiqueta nova. **Porção, "Restante" ou lote inteiro usados em parte** (decisão do usuário): a sobra vira uma **porção nova do mesmo lote** ("Sobra da Porção 2 · 0,5 L"), com a fabricação e a validade do lote (nunca renova); a porção antiga fica **"Substituída"** e o QR dela é recusado ("Etiqueta substituída: use a etiqueta da sobra"). A devolução conclui na hora e abre a prévia da etiqueta; a sobra fica **"Etiqueta pendente"** até ser impressa e, enquanto isso, não pode ser separada. Uma sobra pode gerar outra sobra. O limite de 50 etiquetas (decisão 46) vale só na conclusão. O "Sem lote" volta só como quantidade, sem etiqueta. **Separado vencido não é devolvido** ("vencido: registre a perda", decisão 64). A devolução **avisa, sem bloquear**, quando deixa uma OP pendente sem cobertura ("a OP-091 ficará sem 1 L separado"). A tabela de Separação mostra há quanto tempo cada item está separado, sem nada automático. Descartados: etiqueta nova só sugerida (o pote fica com a etiqueta errada), etiqueta bloqueante (a impressora trava a devolução) e sem etiqueta nova (etiqueta e conteúdo divergem). |

### H. Telas, specs e entrega (lote 5, recomendações aceitas pelo usuário em 2026-11-04)

| # | Decisão |
|---|---------|
| 81 | **Código no `inventory`** (P41, fecha a P32): modos de conservação, lotes, alocações, separações e porções, e impressões ficam no `inventory`. O `recipes` lê os modos pelo `inventory/public.py`; o `production` cria o lote e consome o separado pelo `public.py`. Nenhum módulo importa o `production` (decisão 1). As telas ficam no menu Produções e chamam as rotas do estoque. Descartados: módulo novo `lots` (dependência circular com o livro-razão) e no `production` (o estoque conheceria a produção). |
| 82 | **Abas no topo das páginas de Produções** (P42): "Visão Geral · Lotes e Validade · Separação"; o menu lateral continua com um item só. Rotas: `/producao`, `/producao/lotes`, `/producao/separacao`, `/producao/lotes/:lotId`; o link do QR (`/l/:lotId`, decisão 79) leva ao detalhe do lote depois do login. Descartados: submenu no menu lateral (spec do layout compartilhado; diverge do Figma) e botões no cabeçalho (páginas diárias escondidas). |
| 83 | **Modos de conservação em Fichas Técnicas** (P43): página "Modos de conservação" ao lado de "Categorias", só para o admin (decisão 52). Descartados: Configurações (tela ainda inexistente) e Estoque (longe da ficha, onde o prazo é usado). |
| 84 | **Previews das telas sem frame feitos pelo agente** (P44, **(corrigido)**: a recomendação era o usuário desenhar a Separação e o modal; decisão do usuário: o agente cria os previews de **todas** as telas sem frame, D10). Lista: página Separação; modal "Separar insumo" (QR, código com prefixo, atalhos, "Sem lote"); devolução com a etiqueta da sobra; diálogo de conclusão com a cobertura do separado (variação do `536-2`); leitura e cobertura no detalhe da OP; coluna "Separado" e ficha sem validade na Nova Produção; cadastro de modos; bloco "Validade" na ficha; bloco "Lotes" no detalhe do insumo e botão "Ver lotes" (decisão 88); campo "Lote" na Saída; abas e alertas da Visão Geral de Produção. **Formato e momento (decisão do usuário):** os previews são produzidos nesta sessão, validados pelo usuário e vêm **antes de todas as specs**, porque podem revelar dados que o backend precisa entregar. **(corrigido em 2026-11-04):** ficaram versionados em SVG em `previews/` (removidos em 2026-12-21; a lista das telas e as escolhas V1 a V8 estão no [Anexo B](#anexo-b-previews-das-telas-sem-frame-2026-11-04)); os frames no Figma entram depois. São referência de layout e conteúdo: a implementação traduz as telas para os componentes e o formato do sistema. |
| 85 | **Ajustes nos frames aplicados nas specs** (P45, D8): vírgula decimal; no `533-2`, busca "Buscar por insumo ou lote", "Exibindo N lotes", botão "Separar insumo", alerta "Saldo sem lote" e "até 4 °C"; no `535-2`, "Registrar Saída" e "Ver em Movimentações" só para admin e estoquista, saldo com guardado e separado, situação de cada porção na tabela "Etiquetas"; no `536-2`, a cobertura do separado com o botão rápido e o "Concluir" desabilitado enquanto faltar. Os frames não mudam. Descartados: atualizar os frames antes (trabalho de design antes das specs) e só os ajustes de regra (sobras de texto na tela). |
| 86 | **15 specs em 3 lotes de revisão** (P46, §5): backend da fundação (Inventory 16, Tech-spec 10, Inventory 17, Inventory 18), backend da OP e da etiqueta (Transactions 13, Production 07, Inventory 19) e telas (UI 08, UI 09, Tech-spec 11, Production 08, Production 09, Production 10, Inventory 20, Transactions 14). Uma spec por vez, cada uma aprovada antes da próxima. **(corrigido em 2026-11-04):** os componentes base são UI 08 e UI 09, porque a `SPEC-07-FIGMA-PARITY-MOVEMENTS-UI` já existe. Descartados: ~8 specs maiores (difíceis de revisar) e specs verticais (contraria a skill `spec` §2.4). |
| 87 | **Branch e entrega** (P47): a série segue na `feat/production`; antes de implementar, a `develop` entra **por merge** (rebase proibido, `AGENT.md` §6.3); um commit por spec; **um PR novo** para a `develop` no fim (o [#22](https://github.com/dzim-almeida/ristoapp/pull/22), das partes 1 e 2, foi mergeado em 2026-11-02 e não é reaproveitado). Câmera e impressora ficam "não verificado" no container, para teste do usuário no tablet; no fim, sugerir a skill `handbook` (skill `doc` §7.4). Descartados: branch nova com cópia dos commits e dois PRs (planejamento e implementação). |
| 88 | **Botão "Ver lotes" no estoque de semi-preparados** (decisão do usuário): na Visão Geral do Estoque com o seletor em "Semi-preparado" (`/estoque?tipo=semi-preparado`, Inventory 13), um botão "Ver lotes" leva à página Lotes e Validade (`/producao/lotes`, frame `533-2`). Para todos os papéis. Entra na Inventory 20. |

### I. Contrato e escrita das specs (recomendações aceitas pelo usuário em 2026-11-04)

| # | Decisão |
|---|---------|
| 89 | **§4 aprovada** (P49): endpoints e códigos de erro da §4 são a base das specs; cada spec fecha corpos, schemas e casos. |
| 90 | **Teto abaixo das fichas é recusado** (P50): baixar o teto de um modo abaixo do prazo de fichas que já o usam é recusado com a lista das fichas (`SHELF_LIFE_CEILING_BELOW_RECIPES`, 409). Descartados: permitir e marcar as fichas (fichas inválidas abrindo OP) e reduzir o prazo das fichas sozinho (muda fichas sem ninguém ver). |
| 91 | **Nome da empresa na etiqueta vem da sessão** (P51): a etiqueta é montada no navegador com `company.trade_name` da sessão (`features/auth/schemas/session.schema.ts`); os dados da etiqueta da API não trazem o nome. Nenhuma mudança no `auth/public.py`. Descartados: função nova no `auth/public.py` e spec própria do `auth`. |
| 92 | **Todas as specs escritas de uma vez** (decisão do usuário; **corrige** a parte "uma spec por vez" da 86 e a skill `spec` §0): as 15 specs são escritas na mesma rodada e revisadas pelo usuário em conjunto; a ordem de implementação do roteiro não muda. |
| 93 | **Specs aprovadas e ajustes da análise de implementação** (decisão do usuário em 2026-11-05): as 15 specs estão aprovadas. Na análise antes do backend, o usuário aceitou: **(A)** a consulta de uso dos modos aceita vários módulos (`register_usage_check` acumula), a Production 07 registra a dela, e a FK `RESTRICT` de um modo em uso vira `409 CONSERVATION_MODE_IN_USE`; **(B)** "soma dos lotes ≤ saldo do insumo" (decisão 44) é conferida no serviço, com o insumo travado, e coberta pelo teste de invariantes, sem gatilho no banco; **(C)** o `inventory/public.py` ganha na Inventory 17 a leitura de lotes por id e das alocações por referência, para a Production 07 não mexer em outro módulo; **(D)** lote inteiro: várias separações por quantidade (só o guardado é conferido), a porção volta a "Guardada" quando não sobra separado, e a sobra da devolução em parte é tudo o que restou no pote (devolvido + guardado), com a etiqueta antiga "Substituída". P24 segue aberta: os prazos padrão e tetos da Inventory 16 §6.3 entram como estão. Implementação direta dos lotes de backend B1 a B5, parando só em dúvida. |

## 3. Consequências

_Preenchido conforme os lotes fecham._

- **Revisões em decisões anteriores:** decisão 5 do acordo 1–2 (Perda e Ajuste passam a ser barrados sobre o separado, decisão 62); decisão 46 (porção com situação, decisão 61); a Inventory 14 recebe nota de revisão na spec que mudar o saldo livre (decisão 62).
- **Dados:** no `inventory`, lotes, alocações, separações (com as porções) e modos de conservação; na ficha, os prazos por modo; na OP, os prazos copiados, o modo escolhido e o porcionamento.
- **Papéis:** o cozinheiro ganha separar, devolver e a perda por validade do separado vencido (decisão 64).

## 4. Endpoints e códigos de erro

Rascunho do contrato para orientar as specs (regra `api-contract`); cada spec fecha os corpos, os schemas e os casos. Todas as rotas filtram por `company_id` do `SecurityContext`; registro de outra empresa é `404`. Sem valores em R$ nos lotes (PDF §8). Decimais em string; datas em ISO 8601 com fuso.

### 4.1. `inventory` (prefixo `/api/v1/inventory`)

| Método e rota | Papéis | O quê | Spec |
|---------------|--------|-------|------|
| `GET /conservation-modes` | todos | Lista paginada (`search`, `status`) com o número de fichas que usam cada modo | Inventory 16 |
| `GET /conservation-modes/options` | todos | Modos ativos, sem paginação (limite de 10, decisão 52) | Inventory 16 |
| `POST /conservation-modes` · `POST /conservation-modes/suggested` | admin | Cadastrar; inserir os 3 sugeridos (idempotente) | Inventory 16 |
| `PATCH /conservation-modes/{mode_id}` · `PATCH .../status` · `DELETE /conservation-modes/{mode_id}` | admin | Editar (nome, faixa, prazo padrão, teto); ativar e inativar; excluir só sem uso | Inventory 16 |
| `GET /lots` | todos | Lista paginada (busca por insumo ou código, `status`, `category_id`, `item_id`), ordenada pela validade | Inventory 17 |
| `GET /lots/summary` | todos | Cards: válidos, vencem em 24 h, vencidos com saldo, saldo sem lote | Inventory 17 |
| `GET /lots/by-code?code=OP-2026-084` | todos | Lote pelo código digitado (decisão 60) | Inventory 17 |
| `GET /lots/{lot_id}` | todos | Lote com guardado, separado, situação e porções | Inventory 17 |
| `POST /lots/{lot_id}/discard` | todos | "Descartar lote": Perda "Validade vencida" do saldo vencido (decisão 69) | Inventory 17 |
| `GET /items/{item_id}` (muda) | todos | `ItemOut` ganha sem lote, separado e vencido; o livre passa a ser o da decisão 62 | Inventory 17, 18 |
| `GET /separations` · `GET /separations/summary` | todos | Separação agrupada por insumo, com a cobertura das reservas ativas (V2); cards | Inventory 18 |
| `POST /separations` | todos | Separar: porções de um lote (QR ou código), quantidade de lote inteiro ou do "Sem lote" (decisões 60 e 63) | Inventory 18 |
| `POST /separations/returns` | todos | Devolver ao guardado, com sobra e etiqueta pendente (decisão 80) | Inventory 18 |
| `POST /separations/expired-losses` | todos | Perda por validade do separado vencido (decisão 64) | Inventory 18 |
| `POST /movements` (muda) | admin, estoquista | Ordem automática e alocações (decisão 66); lote opcional na Saída e no Ajuste positivo (decisões 68 e 49); Saída, Ajuste e Perda só sobre o guardado (decisão 62). `MovementOut` ganha os lotes tocados | Inventory 17, 18, Transactions 13 |
| `POST /movements/{movement_id}/reversal` (muda) | admin | Devolve aos mesmos lotes, no guardado (decisão 71) | Inventory 17 |
| `GET /lots/{lot_id}/movements` | todos | Histórico do lote (destino), paginado, com o rótulo "Consumo em OP" (decisão 72) | Inventory 19 |
| `GET /lots/{lot_id}/inputs` | todos | Origem do lote: insumos usados e de quais lotes vieram (acrescentada na Inventory 19 D2) | Inventory 19 |
| `GET /lots/{lot_id}/labels` | todos | Dados das etiquetas, situação de cada porção e histórico de impressão | Inventory 19 |
| `POST /lots/{lot_id}/label-prints` | todos | Registra a impressão das etiquetas pedidas e devolve os dados para imprimir (decisão 77) | Inventory 19 |
| `inventory/public.py` (novo) | — | Modos para o `recipes`; criar o lote e as porções na conclusão; consumir o separado pelo PVPS; cobertura por insumo para a OP | Inventory 16, 17, 18 |

### 4.2. `recipes` (prefixo `/api/v1/recipes`)

| Mudança | Spec |
|---------|------|
| `POST /recipes` e `PATCH /recipes/{recipe_id}` aceitam `shelf_lives` (modo, valor, unidade em horas ou dias) na sub-receita; obrigatório em sub-receita nova ou editada (decisão 56) | Tech-spec 10 |
| `RecipeOut` ganha `shelf_lives`; `RecipeListOut` ganha `has_shelf_life` (selo "Sem validade") | Tech-spec 10 |
| `recipes/public.py`: a ficha para a OP inclui os prazos por modo | Tech-spec 10 |

### 4.3. `production` (prefixo `/api/v1/production`)

| Mudança | Spec |
|---------|------|
| `POST /orders/preview` e `POST /orders`: recusa ficha sem validade; a prévia ganha `separated_quantity` por insumo (`null` no bruto); a abertura copia os prazos (decisões 55 e 56) | Production 07 |
| `GET /orders`: linha da OP pendente ganha a situação da separação (V6); a concluída ganha o código do lote | Production 07 |
| `GET /orders/{order_id}`: prazos copiados, cobertura por insumo semi-preparado com o lote sugerido; na concluída, o lote, o modo, o porcionamento e os lotes consumidos | Production 07 |
| `POST /orders/{order_id}/completion`: corpo ganha `conservation_mode_id` e o porcionamento; exige o separado (decisão 59); devolve o lote criado, a validade e o motivo do menor prazo | Production 07 |
| `POST /orders/{order_id}/cancellation`: perda culposa tira do separado primeiro (decisão 73), sem mudança de corpo | Production 07 |

### 4.4. Códigos de erro previstos

| Código | Status | Quando |
|--------|--------|--------|
| `CONSERVATION_MODE_NOT_FOUND` | 404 | Modo inexistente ou de outra empresa |
| `CONSERVATION_MODE_ALREADY_EXISTS` | 409 | Nome repetido na empresa |
| `CONSERVATION_MODE_LIMIT_REACHED` | 409 | 11º modo ativo (decisão 52) |
| `CONSERVATION_MODE_IN_USE` | 409 | Excluir modo usado por ficha, OP ou lote |
| `CONSERVATION_MODE_INACTIVE` | 422 | Modo inativo adicionado a uma ficha |
| `DEFAULT_SHELF_LIFE_ABOVE_MAX` | 422 | Prazo padrão do modo acima do teto |
| `SHELF_LIFE_REQUIRED` | 422 | Sub-receita sem modo de conservação |
| `SHELF_LIFE_ABOVE_MAX` | 422 | Prazo da ficha acima do teto do modo |
| `RECIPE_WITHOUT_SHELF_LIFE` | 422 · 409 | Abrir OP de ficha sem validade (422); concluir OP antiga cuja ficha não tem validade (409, decisão 57) |
| `LOT_NOT_FOUND` | 404 | Lote inexistente ou de outra empresa (inclusive pelo link do QR) |
| `LOT_EXPIRED` | 409 | Separar, escolher na Saída ou imprimir lote vencido |
| `LOT_DEPLETED` | 409 | Separar, descartar ou imprimir lote esgotado |
| `LOT_NOT_EXPIRED` | 409 | "Descartar lote" de lote válido |
| `LOT_ITEM_MISMATCH` | 422 | Lote informado não é do insumo da movimentação |
| `EXPIRED_STOCK_ONLY` | 409 | Saída quando só sobra saldo vencido ("2 kg vencidos; descarte antes de usar") |
| `SEPARATED_STOCK_LOCKED` | 409 | Saída, Ajuste ou Perda manual acima do guardado ("2 L separados; devolva ou registre a perda na tela de Separação") |
| `PORTION_NOT_FOUND` | 404 | Porção inexistente no lote |
| `PORTION_ALREADY_SEPARATED` · `PORTION_USED` · `PORTION_REPLACED` · `PORTION_LABEL_PENDING` | 409 | Leitura de porção já separada, usada, substituída ("use a etiqueta da sobra") ou com etiqueta pendente |
| `INSUFFICIENT_STORED_STOCK` | 409 | Separar mais do que o guardado válido |
| `RETURN_TOTAL_MISMATCH` | 422 | A soma da devolução não fecha o separado (decisão 80) |
| `SEPARATED_EXPIRED_NOT_RETURNABLE` | 409 | Devolver separado vencido |
| `SEPARATED_NOT_EXPIRED` | 409 | Perda por validade de separado válido |
| `SEPARATED_STOCK_INSUFFICIENT` | 409 | Concluir OP sem separado válido suficiente (com a lista dos insumos e quanto falta) |
| `CONSERVATION_MODE_NOT_ALLOWED` | 422 | Modo da conclusão fora dos prazos copiados pela OP |
| `PORTIONING_EXCEEDS_YIELD` · `LABEL_LIMIT_EXCEEDED` | 422 | Porções × quantidade acima do rendimento real; mais de 50 etiquetas (decisão 46) |
| `PORTION_UNIT_NOT_COMPATIBLE` | 422 | Medida da porção de outra grandeza que a da OP (acrescentado na Production 07 D2) |
| `PORTION_NOT_PRINTABLE` | 409 | Imprimir porção usada ou substituída (decisão 77) |
| `SHELF_LIFE_CEILING_BELOW_RECIPES` | 409 | Baixar o teto de um modo abaixo do prazo de fichas que o usam (decisão 90) |
| `PORTIONS_REQUIRED` | 422 | Separar por quantidade um lote porcionado: lê-se ou escolhe-se as porções (acrescentado na Inventory 18) |
| `NOTHING_SEPARATED` | 409 | Devolver ou declarar perda por validade de lote sem nada separado (acrescentado na Inventory 18) |

Os códigos já publicados (`INSUFFICIENT_FREE_STOCK`, `INSUFFICIENT_STOCK`, `ORDER_NOT_PENDING`, `ITEM_NOT_FOUND`, `MOVEMENT_NOT_REVERSIBLE`) mantêm o significado; mudam só as contas do livre (decisões 62 e 70).

## 5. Mapeamento das specs

A série cruza módulos: as specs ficam na pasta de cada módulo. Ordem e passos no [roteiro](../../specs/production/ROTEIRO-IMPLEMENTACAO-PARTE-3.md).

| Revisão | Ordem | Spec | Camada | Conteúdo | Depende de |
|---------|-------|------|--------|----------|------------|
| 1 | 1 | Inventory 16 | Backend | Modos de conservação | Inventory 14 |
| 1 | 2 | Tech-spec 10 | Backend | Validade na ficha, selo, ficha para a OP com prazos | Inventory 16, Tech-spec 09 |
| 1 | 3 | Inventory 17 | Backend | Lotes, porções, alocações, "Sem lote", ordem automática, situações, vencido no livre, descarte, estorno | Inventory 16 |
| 1 | 4 | Inventory 18 | Backend | Separação, devolução com sobra, perda por validade, movimentações só no guardado | Inventory 17 |
| 2 | 5 | Transactions 13 | Backend | Lote opcional na Saída e no Ajuste positivo, lotes no `MovementOut` | Inventory 18 |
| 2 | 6 | Production 07 | Backend | OP com prazos, bloqueio sem validade, virada, conclusão com modo, porcionamento, menor prazo, consumo do separado e lote, perda culposa | Tech-spec 10, Inventory 18 |
| 2 | 7 | Inventory 19 | Backend | Etiquetas, impressões, histórico do lote | Inventory 18, Production 07 |
| 3 | 8 | UI 08 | Frontend | Leitor de QR e campo de código com prefixo | — |
| 3 | 9 | UI 09 | Frontend | Etiqueta 60×40 e impressão | — |
| 3 | 10 | Tech-spec 11 | Frontend | Modos de conservação e bloco "Validade" | Tech-spec 10 |
| 3 | 11 | Production 08 | Frontend | Abas, Lotes e Validade, detalhe do lote, alertas da Visão Geral | Inventory 19, UI 09 |
| 3 | 12 | Production 09 | Frontend | Separação, separar e devolver | Inventory 18, UI 08, UI 09, Production 08 |
| 3 | 13 | Production 10 | Frontend | Conclusão, prévia das etiquetas, detalhe da OP, Nova Produção | Production 07, Production 09 |
| 3 | 14 | Inventory 20 | Frontend | Bloco "Lotes" no insumo e botão "Ver lotes" | Inventory 17, Production 08 |
| 3 | 15 | Transactions 14 | Frontend | Lote na Saída, rótulo "Consumo em OP", recusas novas | Transactions 13, UI 08 |

## 6. Pontos pendentes

| # | Ponto | Onde fecha |
|---|-------|------------|
| ~~P1~~ a ~~P6~~ | Fechados em 2026-11-04 (decisões 43 a 48) | — |
| ~~P7~~, ~~P8~~ | Fechados em 2026-11-04 (decisões 49 a 51) | — |
| ~~P9~~ | Fechado em 2026-11-04 (decisão 52) | — |
| ~~P10~~ a ~~P15~~ | Fechados em 2026-11-04 (decisões 53 a 58) | — |
| ~~P16~~ a ~~P18~~, P25 a P29 | Fechados em 2026-11-04 pela proposta de separação (decisões 59 a 66) | — |
| ~~P19~~ a ~~P23~~, ~~P30~~, ~~P31~~ | Fechados em 2026-11-04 (decisões 67 a 73) | — |
| ~~P34~~ | Fechado em 2026-11-04 (decisão 80) | — |
| ~~P41~~ a ~~P47~~ | Fechados em 2026-11-04 (decisões 81 a 87) | — |
| ~~P48~~ | Previews validados em 2026-11-04 (decisão 84; V1 a V8 no [Anexo B](#anexo-b-previews-das-telas-sem-frame-2026-11-04)) | — |
| ~~P49~~ a ~~P51~~ | Fechados em 2026-11-04 (decisões 89 a 91) | — |
| ~~P35~~ a ~~P40~~ | Fechados em 2026-11-04 (decisões 74 a 79) | — |
| P24 | Confirmar os tetos da decisão 52 com o responsável técnico do restaurante (nutricionista) | Antes da spec dos modos |

## Anexo A. Medição da tabela de lotes e de alocação (2026-11-04)

Teste descartável em PostgreSQL 16 local (container com 16 GB de RAM, cache quente), com as tabelas propostas: 250 empresas × 30 semi-preparados × 20 OPs por dia × 1 ano = **1,8 milhão de lotes e 10 milhões de alocações** (5 por lote + 10% do "Sem lote"), o equivalente a 250 restaurantes médios por um ano. Scripts: `schema.sql`, `queries.sql` e `report.sql` no scratchpad da sessão (não versionados).

| Tabela | Linhas | Dados | Índices | Total | Bytes por linha |
|--------|--------|-------|---------|-------|-----------------|
| Lotes | 1,8 mi | 302 MB | 144 MB | 446 MB | 256 |
| Alocações | 10 mi | 1.031 MB | 1.043 MB | 2,1 GB | 217 |

| Consulta | Índice usado | Linhas lidas | Tempo |
|----------|--------------|--------------|-------|
| PVPS: travar os lotes com saldo do insumo, por validade | parcial (empresa, insumo, validade) onde saldo > 0 — 1,4 MB | 4 | 0,11 ms |
| Histórico de um lote | (lote, data) | 5 | 0,02 ms |
| Estorno: alocações de um lançamento | (lançamento) | 1 | 0,04 ms |
| Cards "Vencem em 24 h" e "Vencidos com saldo" | parcial do PVPS | 100 | 0,05 ms |
| Lista de lotes, página de 10 · total da empresa | (empresa, validade) | 10 · 7.300 | 0,15 ms · 1,4 ms |
| Escrita de uma Saída (trava, 2 saldos, 3 alocações) | — | — | ~1 ms |
| Relatório do mês de uma empresa, sem · com índice (empresa, data) | varredura · (empresa, data) +141 MB | 10 mi · 3.641 | 332 ms · 8 ms |

**Volumes por perfil** (premissas aceitas pelo usuário em 2026-11-04):

| Perfil | OPs por dia | Saídas de semi-preparado por dia | Alocações por ano | Espaço por ano (lotes + alocações) |
|--------|-------------|----------------------------------|-------------------|------------------------------------|
| Pequeno | 5 | 15 | ~13 mil | ~3 MB |
| Médio | 20 | 40 | ~40 mil | ~11 MB |
| Grande | 60 | 150 | ~130 mil | ~34 MB |
| SaaS, 100 restaurantes médios | — | — | ~4 mi | ~1,1 GB |
| SaaS, 1.000 restaurantes médios | — | — | ~40 mi | ~11 GB |

As consultas por índice crescem em escala logarítmica (de 10 para 100 milhões de linhas, cerca de um nível a mais na árvore); o índice do PVPS guarda só os lotes com saldo e não cresce com o histórico. Crescem de forma linear o espaço em disco e os relatórios que varrem a tabela. No Neon, a latência de rede por ida e volta pesa mais que as consultas medidas.

## Anexo B. Previews das telas sem frame (2026-11-04)

Previews feitos pelo agente e validados pelo usuário em 2026-11-04 (decisão 84). São **referência de layout e de conteúdo**: a implementação traduz cada tela para os componentes, os tokens e os padrões do sistema (decisão do usuário), não copia o preview. Os frames no Figma entram depois. Dados fictícios; o QR é ilustrativo. Os arquivos SVG dos previews, antes em `previews/`, foram removidos do repositório em 2026-12-21 (só `.md` em `.agent/docs`); ficam a lista das telas e as escolhas validadas.

| Grupo | Preview | Decisões |
|-------|---------|----------|
| 1 · Cozinha | Página Separação | 59, 60, 63, 64, 80 |
| 1 · Cozinha | Separar insumo, digitando o código | 60, 61 |
| 1 · Cozinha | Separar insumo, lendo o QR | 60, 61, 78, 79 |
| 1 · Cozinha | Devolver ao estoque | 80 |
| 1 · Cozinha | Etiqueta da sobra | 74, 77, 80 |
| 2 · Produção | Detalhe da OP pendente com a separação | 55, 59, 60 |
| 2 · Produção | Concluir produção com a cobertura do separado | 46, 54, 59, 60 |
| 2 · Produção | Nova Produção com "Separado" e ficha sem validade | 56, 60 |
| 3 · Demais | Visão Geral de Produção com abas e alertas | 58, 59, 82 |
| 3 · Demais | Modos de conservação | 52, 83 |
| 3 · Demais | Novo modo de conservação | 52 |
| 3 · Demais | Bloco "Validade" na ficha | 53, 55, 56 |
| 3 · Demais | Estoque de semi-preparados com "Ver lotes" | 88 |
| 3 · Demais | Bloco "Lotes" no detalhe do insumo | 45, 49, 59, 69, 70 |
| 3 · Demais | Saída com lote | 62, 66, 68 |

### Escolhas validadas nos previews

| # | Escolha |
|---|---------|
| V1 | Cada leitura de QR já separa a porção; "Desfazer" devolve |
| V2 | Tabela da Separação agrupada por insumo, com a linha de cobertura ("Separado 2 L · Pedido pelas OPs pendentes 4 L · Faltam 2 L") |
| V3 | O diálogo de conclusão mostra o lote e a porção que o PVPS vai consumir |
| V4 | Na Nova Produção, o status segue o saldo livre; "Separado" é informativo |
| V5 | Ficha sem validade aparece bloqueada na busca da Nova Produção, com o aviso e o link para a ficha |
| V6 | A OP pendente da Visão Geral mostra o selo "Falta separar" ou "Separado" |
| V7 | A lista do estoque de semi-preparados não muda: só o botão "Ver lotes" e a nota |
| V8 | Modos de conservação sem ícones e sem citação da RDC 216 na tela |

## 7. Fora do escopo (registrado)

- Fuso horário por empresa (decisão 41).
- Folha A4 de etiquetas adesivas (decisão 75).
- Frames no Figma das telas desta fase (decisão 84: entram depois, a partir dos previews).
- Normas sanitárias estaduais e municipais (decisão 40).
- Do PDF §12, salvo decisão em contrário nos lotes: PIN de liberação e trava de tolerância com bloqueio, lote de insumo bruto, congelar ou descongelar um lote depois de produzido, alérgenos e ingredientes na etiqueta, layout de etiqueta por restaurante, impressão Bluetooth direta.
