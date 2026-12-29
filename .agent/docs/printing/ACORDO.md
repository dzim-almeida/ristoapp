# Acordo — `printing` (impressão de etiquetas pelo celular)

_Última atualização: 2026-12-29 · Status: **em discussão** (lote 1 aberto, §6)_

Planeja a impressão das etiquetas de lote numa impressora do restaurante a partir de qualquer aparelho, inclusive o celular. O RistoApp guarda uma **fila de impressão**, e um **agente** instalado num computador do restaurante busca os trabalhos e os manda para a impressora. As specs vão citar as decisões pelo número.

Origem de cada decisão: **[U]** decidida pelo usuário · **[R]** recomendação do agente, ainda não confirmada.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| Conversa com o usuário (2026-12-29) | Objetivo, impressora piloto (Zebra ZD220) e a escolha do agente próprio com fila no RistoApp |
| [Acordo da produção, parte 3](../production/ACORDO-LOTES.md) | Decisões 74 a 80 e 91: conteúdo da etiqueta, 60 × 40 mm, impressão pelo navegador, registro do pedido, QR |
| [Acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) | Decisão 97: etiqueta sem impressão confirmada não pode ser lida |
| [Acordo do `operational`](../operational/ACORDO.md) | Pareamento, token e revogação do aparelho (decisões 2 a 7 e 54) |
| Código | `inventory/services/labels.py`, `inventory/routers/lots.py`, `operational/{security,constants}.py`, `operational/services/devices.py`, `operational/routers/declared.py`, `frontend/src/shared/composables/useLabelPrint.ts`, `frontend/src/shared/utils/lot-label.ts`, `BaseLabel.vue`, `backend/Dockerfile` |
| Documentação pública | Zebra, TP-Link e Suflex (§1.3 e §1.4) |

### 1.2. Fatos do sistema

| # | Fato | Fonte |
|---|------|-------|
| F1 | A etiqueta é impressa pelo diálogo do navegador, então só sai em impressora instalada no próprio aparelho | `useLabelPrint.ts` |
| F2 | O registro da impressão é gravado **antes** do diálogo, e a sobra passa de "etiqueta pendente" para "guardada" nesse momento, mesmo que nada saia no papel | `inventory/services/labels.py` (`register_label_prints`), `useLotLabels.ts` |
| F3 | No app, só admin e estoquista registram impressão. O cozinheiro imprime no aparelho compartilhado, com o nome declarado e sem PIN | `inventory/routers/lots.py`, `operational/routers/declared.py` |
| F4 | O `inventory` nunca importa outro módulo de negócio, e módulos só conversam pelo `public.py` | `rules/backend-architecture.md` §4 |
| F5 | O `operational` já depende do `inventory` | `CODEMAP.md` |
| F6 | O nome da empresa na etiqueta vem da sessão do navegador; o aparelho compartilhado imprime sem ele. O `auth/public.py` não expõe o nome | `lot-label.ts`, `useLotLabels.ts`, `auth/public.py` |
| F7 | As datas saem no fuso do aparelho que imprime. Não há fuso por empresa | `lot-label.ts`, decisão 41 da parte 3 |
| F8 | O link do QR tem cerca de 78 caracteres: QR versão 5, 37 módulos. Com 17 mm a 203 dpi, cada módulo tem 3,68 pontos (valor quebrado). Com 4 pontos por módulo, o QR tem 18,5 mm | Medido com `qrcode@1.5.4` em 2026-12-29 |
| F9 | O rodapé da etiqueta tem 1,53 mm, cerca de 12 pontos de altura a 203 dpi | `BaseLabel.vue` |
| F10 | O backend roda num processo só. Não há WebSocket nem tarefa em segundo plano | `backend/Dockerfile`, `backend/src/` |

### 1.3. Fatos do equipamento

| # | Fato | Fonte |
|---|------|-------|
| F11 | A ZD220 tem só USB, sem opcional de rede | [FAQ da Zebra](https://www.zebra.com/content/dam/zebra_dam/en/faq/zd200-series-faq-a4-en-us.pdf) |
| F12 | 203 dpi, ZPL II e EPL2, até 104 mm de largura de impressão | [Ficha técnica](https://prod-www.zebra.com/content/dam/zebra_dam/en/tech-specs/zd220-tech-specs-en-us.pdf) |
| F13 | Quando acaba a etiqueta ou o ribbon, ou a tampa abre, a impressora reimprime a etiqueta interrompida depois de corrigido o problema (`^JZ`, ligado por padrão) | [Guia ZPL](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-zpl-zpl-commands/r-zpl-jz.html) |
| F14 | Sem etiqueta, sem ribbon ou com a tampa aberta, a impressora pode não responder ao pedido de status | [Guia ZPL](https://docs.zebra.com/us/en/printers/software/zpl-pg/c-sgd-commands-from-a-to-d/r-sgd-device-host-status.html) |
| F15 | Um adaptador USB → rede (ex.: TP-Link) vira impressora do Windows por porta TCP/IP (RAW, 9100). A compatibilidade com a ZD220 **não foi confirmada** | [FAQ da TP-Link](https://www.tp-link.com/br/support/faq/1622/) |

### 1.4. Referência de mercado: Suflex

Consulta às páginas públicas em 2026-12-29.

| O que a Suflex publica | Fonte |
|------------------------|-------|
| Acesso **pelo navegador**, no computador, celular ou tablet ("Basta fazer login pelo navegador") | [suflex.com.br](https://suflex.com.br/) |
| Impressora obrigatória: **Zebra ZD220**, alugada ou comprada pelo cliente | [suflex.com.br](https://suflex.com.br/), [planos](https://suflex.com.br/planos/) |
| Etiqueta de BOPP removível, "60×60 cm" (o site diz cm; provavelmente mm) | [suflex.com.br](https://suflex.com.br/) |
| Taxa única de implementação **por ponto de impressão** | [planos](https://suflex.com.br/planos/) |
| Tutorial "Como trocar o ribbon", o que indica a ZD220**t** (transferência térmica) | [tutoriais](https://materiais.suflex.com.br/videos-tutoriais) |

**Não publicado:** como o celular chega à impressora (computador, adaptador de rede, mini-computador ou programa). Não apareceu aplicativo na busca da Play Store. O adaptador de rede é **hipótese**, não fato. Como a ZD220 só tem USB (F11) e a Suflex imprime a partir do celular, algum equipamento faz a ponte. Só a foto de uma instalação ou o suporte deles confirma qual.

**O que aproveitamos:** o mesmo desenho (web em qualquer aparelho, uma impressora homologada, o ponto de impressão como unidade de instalação) e a etiqueta de BOPP com ribbon.

---

## 2. Decisões

### A. Arquitetura

| # | Decisão | Origem |
|---|---------|--------|
| 1 | **Fila no RistoApp e agente próprio.** O aparelho só cria o trabalho. O agente, num computador do restaurante, busca e imprime. Descartados: impressão direta pela rede local (bloqueios do Safari e do Chrome, configuração por celular) e PrintNode (terceiro, custo em dólar), que fica como plano B sobre a mesma fila | [U] |
| 2 | **Módulo novo `printing`**, dependente de `auth` e `inventory` pelo `public.py`. O `operational` passa a depender dele. O `inventory` não o importa (F4), e pôr a fila no `operational` misturaria o aparelho da cozinha com a impressora | [R] |
| 3 | **Estação de impressão** é o computador com o agente. Entidade própria, nunca usuário nem autor. Uma estação tem uma impressora no piloto | [R] |
| 4 | **O agente imprime numa fila do Windows, em modo RAW.** A mesma saída atende o cabo USB e um adaptador de rede instalado como porta TCP/IP (F15), sem código a mais | [R] |
| 5 | **Conexão de dentro para fora.** O agente abre um WebSocket com o backend, sem porta aberta no roteador. O canal só avisa "há trabalho"; buscar e responder são chamadas HTTP comuns. Consulta em intervalo curto foi descartada porque poderia impedir o banco (Neon) de hibernar | [R] |

### B. Segurança

| # | Decisão | Origem |
|---|---------|--------|
| 6 | **Pareamento igual ao do aparelho da cozinha:** o admin cadastra a estação, recebe um código de uso único (6 caracteres, 10 minutos) e o digita no agente | [R] |
| 7 | **Token próprio da estação**, em cabeçalho `Authorization`, guardado como hash no servidor e protegido no Windows (DPAPI). Só serve para buscar e responder trabalhos da própria estação | [R] |
| 8 | **Revogar tem efeito imediato** e derruba a conexão aberta | [R] |
| 9 | **A empresa vem sempre da linha da estação**, nunca do agente. Trabalho de outra empresa responde `404` | [R] |

### C. Fila e resultado

| # | Decisão | Origem |
|---|---------|--------|
| 10 | **Situações do trabalho:** `queued` → `sent` → `printed`, `failed` ou `uncertain`; e `queued` → `expired` ou `cancelled` | [R] |
| 11 | **Um trabalho = as etiquetas pedidas de um lote** (até 60, o limite atual), num só envio | [R] |
| 12 | **Validade de 10 minutos na fila.** Pedido não buscado expira, para não sair etiqueta esquecida quando o computador ligar | [R] |
| 13 | **Nunca reimprimir sozinho.** Se o agente cair entre mandar e responder, o trabalho fica `uncertain`, e a tela pergunta "A etiqueta saiu?" | [R] |
| 14 | **O registro da impressão passa a ser gravado no `printed`**, em nome de quem pediu. A sobra só sai de "etiqueta pendente" nesse momento. Corrige o F2 e revê a decisão 77 da parte 3 | [R] |
| 15 | **O lote é conferido ao pedir e ao entregar:** vencido, esgotado ou porção já usada não imprime | [R] |
| 16 | **O que "impresso" garante sai do teste na impressora real** (§5, passo 0), por causa do F14 | [R] |

### D. Etiqueta

| # | Decisão | Origem |
|---|---------|--------|
| 17 | **ZPL montado no backend.** O agente não conhece etiqueta: recebe texto pronto. Mudar o layout não exige atualizar os computadores | [R] |
| 18 | **Mesmo conteúdo da decisão 74 da parte 3**, com QR de 4 pontos por módulo (18,5 mm) e letras maiores que as atuais (F8, F9) | [R] |
| 19 | **Fuso enviado por quem pede** (nome IANA, validado), mantendo a decisão 41 da parte 3 | [R] |
| 20 | **Nome da empresa pelo `auth/public.py`**, o que também o põe nas etiquetas do aparelho compartilhado (F6) | [R] |
| 21 | **Endereço do QR por configuração do servidor**, nunca pelo pedido | [R] |

### E. Telas e agente

| # | Decisão | Origem |
|---|---------|--------|
| 22 | **"Configurações › Impressoras"** (admin): cadastro, código, situação online, última impressão, página de teste e revogação | [R] |
| 23 | **Impressão com andamento** na tela atual: "Enviando", "Impressa", "Impressora desligada", "Não saiu" | [R] |
| 24 | **O diálogo do navegador continua** como alternativa, e é o único caminho de quem não tem estação | [R] |
| 25 | **Agente para Windows**, com início automático, reconexão, log local e página de teste. Guarda em disco o que mandou, para sustentar a decisão 13 | [R] |
| 26 | **Agente em Python**, na pasta `print-agent/`, empacotado num instalador. Mantém a linguagem do backend | [R] |

## 3. Consequências

- **Parte 3 da produção:** a decisão 76 (só navegador) e a 77 (registra o pedido) ganham nota de revisão quando este acordo fechar.
- **Contrato do `inventory`:** hoje validar e registrar são uma função só, com `commit`. Passa a expor a leitura validada das etiquetas e o registro confirmado, sem `commit`.
- **Mais de uma instância do backend:** o aviso da decisão 5 vive na memória de um processo (F10). Se o Render passar a rodar várias instâncias, ele precisa de outro mecanismo. Os trabalhos não se perdem: ficam no banco.
- **Deploy do backend:** derruba a conexão; o agente reconecta e busca o que estiver pendente.
- **Privacidade:** o trabalho leva o nome do responsável. O conteúdo é apagado depois de um prazo, a fechar no lote 2.

## 4. Endpoints e códigos de erro (rascunho)

| Rota | Quem | Para quê |
|------|------|----------|
| `GET` e `POST /api/v1/printing/stations` | admin | Listar e cadastrar |
| `POST /printing/stations/{station_id}/pairing-code` · `/revoke` · `/test-page` | admin | Novo código, revogar, testar |
| `GET /printing/availability` | quem imprime | Há estação online? |
| `POST /printing/jobs` | quem imprime | Pedir etiquetas de um lote |
| `GET /printing/jobs/{job_id}` | quem imprime | Andamento |
| `POST /printing/jobs/{job_id}/cancel` · `/resolve` | quem imprime | Cancelar; responder "saiu" ou "não saiu" |
| `POST /printing/agent/pair` | agente | Trocar o código pelo token |
| `POST /printing/agent/jobs/claim` · `/agent/jobs/{job_id}/result` | agente | Buscar e responder |
| `WS /printing/agent/channel` | agente | Aviso de trabalho e presença |
| `POST /api/v1/operational/printing/jobs` | aparelho | Pedido com cozinheiro declarado |

Códigos: `PRINT_STATION_NOT_FOUND` (404), `PRINT_JOB_NOT_FOUND` (404), `PRINT_STATION_OFFLINE` (409), `PRINT_JOB_CLOSED` (409), `STATION_NOT_PAIRED` e `STATION_REVOKED` (401), além dos que já existem para lote e porção.

## 5. Mapeamento das specs

| Ordem | Spec | Camada | Conteúdo | Depende de |
|-------|------|--------|----------|------------|
| 0 | Teste na impressora real (sem spec) | — | ZPL pela fila do Windows, acentos, leitura do QR no celular, falta de etiqueta, adaptador de rede se houver | Impressora e computador |
| 1 | Printing 01 | Backend | Estações, pareamento, revogação | — |
| 2 | Auth 18 | Backend | Nome da empresa no `public.py` | — |
| 3 | Inventory 65 | Backend | Etiquetas validadas e registro confirmado no `public.py` | — |
| 4 | Printing 02 | Backend | Etiqueta em ZPL | 0, 2, 3 |
| 5 | Printing 03 | Backend | Fila, situações, expiração, canal do agente | 1, 4 |
| 6 | Operational 14 | Backend | Pedido pelo aparelho compartilhado | 5 |
| 7 | Printing 04 | Agente | Programa do Windows | 5 |
| 8 | Printing 05 | Frontend | Configurações › Impressoras | 1, 5, design |
| 9 | Printing 06 | Frontend | Imprimir com andamento, no app e no aparelho | 5, 6, design |
| 10 | Printing 07 | Agente | Instalador, assinatura e atualização | 7, piloto |

## 6. Pontos pendentes

**Lote 1 (aberto) — papel e escopo.** A opção A é a recomendada.

| # | Pergunta | A (recomendada) | B | C |
|---|----------|-----------------|---|---|
| 1.1 | Onde o agente roda? | Computador Windows que o restaurante já tem | Mini-computador entregue por nós | Os dois desde o início |
| 1.2 | Qual tamanho de etiqueta? | 60 × 40 mm no piloto, com o tamanho guardado na impressora | 60 × 40 e 60 × 60 desde o início | Trocar para 60 × 60 |
| 1.3 | O cozinheiro imprime pelo próprio celular? | Não: segue pelo aparelho compartilhado | Sim, todas as etiquetas | Sim, só da ordem que ele concluiu |
| 1.4 | Quantas impressoras por restaurante? | Uma no piloto, com o banco pronto para várias | Várias, escolhendo ao imprimir | Várias, cada aparelho com a sua padrão |

**Lote 2 — dados e regras:** prazo da fila, apagamento do conteúdo, histórico, o que fazer com etiqueta incerta.
**Lote 3 — telas:** estados da impressão, aviso de impressora desligada, instalação guiada.

**A confirmar fora do código:** modelo da impressora (ZD220d ou ZD220t) e material da etiqueta; como a Suflex liga a impressora numa instalação real.

## 7. Fora do escopo

- Impressora de rede sem computador, Bluetooth e aplicativo de celular.
- Agente para macOS e Linux.
- Outras impressoras além da ZD220.
- Outros documentos (pedido de compra, folha de contagem).
- Editor de layout da etiqueta.
