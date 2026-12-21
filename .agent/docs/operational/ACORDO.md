# Acordo — `operational` (Dispositivo Operacional e Modo Operacional)

_Última atualização: 2026-11-13 (status em 2026-11-18) · Status: **fechado** (revisão 1) e **implementado**. 21 specs na ordem do [roteiro](../../specs/operational/ROTEIRO-IMPLEMENTACAO.md). Backend implementado em 2026-11-13 (passos 1 a 11); frontend implementado (Operational 06 a 08 em 2026-11-13 e as specs dos outros módulos da série), série concluída em 2026-11-17. O que ficou pendente e o que foi verificado está no [`SUMMARY.md`](./SUMMARY.md)._

Planeja o Modo Operacional: um Dispositivo Operacional cadastrado pelo admin permite que vários cozinheiros usem o mesmo aparelho na cozinha. A identificação individual acontece por PIN de 4 dígitos, só nas ações que alteram estoque de forma irreversível. As demais gravações no aparelho levam um cozinheiro declarado, sem PIN. As specs citam as decisões pelo número. As telas de referência estão em `previews/`.

**Origem:** o documento "RistoApp — Modo Operacional Compartilhado" (versão final para validação, 2026-11-11) foi discutido por partes e reduzido ao escopo abaixo. A divergência em relação a ele está registrada na decisão 49.

> **Revisão 1 (2026-11-13):** verificação em lote com o usuário, depois da revisão do acordo contra o código e os previews. Mudou:
> - **Autoria sem PIN:** toda gravação feita no dispositivo sem PIN leva um cozinheiro declarado (decisão 50). Antes, a separação e a devolução não tinham autor possível, porque `created_by` é obrigatório e aponta para `users`.
> - **Contador de PIN** em transação própria, para o erro não desfazer o incremento (decisões 14 e 27).
> - **Rota `verify-pin` removida** (seção 4): conferia o PIN fora do bloqueio.
> - **Pareamento:** limite por IP e global no lugar de "5 tentativas por código" (decisão 4). Hashes definidos (decisões 4 e 5).
> - **Token em cookie HttpOnly** com checagem de origem (decisão 38; fecha o P4).
> - **Rotas próprias** em `/api/v1/operational` (decisão 51). As rotas do app web não mudam (decisão 52).
> - **Contrato de leitura** como `Protocol` no `core` (decisão 29).
> - **Contrato de erros** com status e `locked_until` (seção 4).
> - **Responsável da OP** em um campo só, derivado de `created_by` e `closed_by`. Sem tabela de histórico (decisões 40, 47 e 48).
> - **Perda de vencidos** segue um lote por vez (decisão 53).
> - **Cadastro com nome no admin** e regeneração por novo código (decisões 3, 5 e 54).
> - **Bloqueio progressivo** do cozinheiro (decisão 24).
> - **Alertas** de bloqueio de dispositivo e de cozinheiro nos últimos 7 dias (decisão 26).
> - **Specs reorganizadas** em 21 specs de 8 módulos, cada mudança na spec do seu módulo, com roteiro único (seção 5).
> - **Telas de produção e de fichas do aparelho** ficam nas features `production` e `recipes`, por causa da regra de imports do frontend.
> - Decisões 28 e 43 corrigidas: a produção muda, e "registrar perda" é o cancelamento por perda.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| Documento "Modo Operacional Compartilhado" (2026-11-11) | Identificação por PIN, abertura em lote, conclusão e cancelamento por outro cozinheiro, perda sem culpa automática, recuperação de PIN, offline (removido), matriz de cenários |
| [`../team/PREOCUPACOES-OPERACIONAIS.md`](../team/PREOCUPACOES-OPERACIONAIS.md) | Discussão anterior: solução A (aparelho confiável + PIN). Este acordo a detalha e reduz |
| [`../auth/SUMMARY.md`](../auth/SUMMARY.md) | Login, sessões, `SecurityContext` por JWT, reautenticação por senha (Auth 16), recuperação de senha pós-MVP |
| [`../team/`](../team/) (Team 03) | `reset_temporary_password`, `set_member_active`, `update_member_role` |
| [`../production/ACORDO.md`](../production/ACORDO.md) | Autoria da OP, trava da OP pendente na conclusão (`_lock_pending`), papéis de produção |
| [`../inventory/ACORDO.md`](../inventory/ACORDO.md) (decisão 15) e [`../transactions/ACORDO.md`](../transactions/ACORDO.md) (decisão 15) | `device_id` vazio em `stock_movements` e na auditoria |
| Código | `auth/dependencies.py`, `auth/public.py`, `auth/credentials.py`, `auth/security/cookies.py`, `core/database/base.py`, `inventory/database/model.py`, `inventory/services/{separations,labels,lots,ledger,audit}.py`, `production/database/model.py`, `production/services/{opening,closing}.py`, `frontend/src/shared/api/client.ts`, `features/production/components/OperatorCard.vue` |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | `SecurityContext` tem `user_id`, `company_id`, `role` e `name`, e é montado só a partir do JWT, sem consulta ao banco. Papel e status só mudam na próxima renovação | `auth/dependencies.py` |
| F2 | `AuditMixin.created_by` e `production_orders.closed_by` são chaves estrangeiras para `users.id`, e `created_by` é obrigatório. Os nomes são copiados em `*_name` | `core/database/base.py`, `production/database/model.py` |
| F3 | Serviços de produção e de inventário recebem `SecurityContext` e não lêem o token. Leituras usam `company_id` e `role` | `production/services/*.py`, `inventory/services/ledger.py` |
| F4 | `verify_user_password` já valida senha, usuário ativo, vínculo ativo, empresa ativa e ausência de senha provisória | `auth/credentials.py` |
| F5 | `device_id` existe e está vazio em `stock_movements` e na auditoria de inventário (`VARCHAR(100)`) | `inventory/database/model.py` |
| F6 | O frontend envia `Authorization: Bearer <JWT>`. O refresh usa cookie HttpOnly entre domínios (`withCredentials`) e as rotas de cookie checam a origem (`verify_origin`). Um 401 dispara a renovação de sessão | `shared/api/client.ts`, `auth/dependencies.py`, `auth/security/cookies.py` |
| F7 | Não existe conceito de dispositivo. `device_info` guarda o User-Agent dos refresh tokens | `auth/database/model.py` |
| F8 | O cozinheiro já abre, conclui e cancela OPs, separa, devolve, descarta lotes e registra perda de vencidos. O que muda é a identificação de quem faz a ação | `production/routers/orders.py`, `inventory/routers/{lots,separations}.py` |
| F9 | Abertura, separação, devolução e reimpressão de etiquetas gravam `created_by = ctx.user_id`. Sem usuário, essas gravações não têm autor válido | `production/services/opening.py`, `inventory/services/{separations,labels}.py` |
| F10 | "Registrar perda" na produção é o cancelamento com `cancel_kind = loss`. A perda de vencidos recebe um lote por chamada (`ExpiredLossRequest{lot_id}`) | `production/services/closing.py`, `inventory/schemas/separations.py` |
| F11 | O detalhe da OP mostra um único cartão "Responsável". O backend não lê `X-Forwarded-For`: atrás do proxy do Render, o IP do cliente não chega sem configurar os cabeçalhos de proxy | `OperatorCard.vue`, `main.py`, `backend/Dockerfile` |

---

## 2. Decisões

### Entidade e pareamento

| # | Decisão |
|---|---------|
| 1 | **Módulo `operational`.** Backend em `modules/operational/`, com `public.py`. Frontend em `features/operational/`. Nomes de módulo Python não aceitam hífen |
| 2 | **Dispositivo Operacional é entidade própria** (tabela `operational_devices`). Não é usuário, não tem linha em `users` nem papel, e nunca aparece como autor. Pode ser tablet, celular, computador ou monitor. Não há campo de tipo: o aparelho é identificado pelo nome |
| 3 | **Campos:** `id`, `company_id`, `name` (obrigatório, ex.: "bancada quente"), `status` (`pending`, `active` ou `revoked`), `token_hash`, `paired_by`, `paired_at`, `revoked_by`, `revoked_at`, `last_seen_at`, mais `created_by` e `created_at` pelo `AuditMixin`. `pending` é o dispositivo cadastrado e ainda não pareado. `last_seen_at` aparece para o admin na lista |
| 4 | **Código de pareamento:** **6 caracteres**, vale **10 minutos**, é de **uso único** e é guardado como HMAC-SHA256 com segredo do servidor (busca direta pelo hash). Gerar um código novo para o mesmo dispositivo invalida o anterior. **Limite de tentativas na rota pública de pareamento:** 10 erros por IP em 10 minutos bloqueiam aquele IP por 10 minutos, e um teto global de erros protege contra varredura distribuída (valor fechado na spec 01). A resposta de erro é genérica ("código inválido ou expirado"), sem contador de tentativas |
| 5 | **Token do dispositivo:** 256 bits aleatórios, emitido na troca do código e entregue só em cookie (decisão 38). Guardado como SHA-256, com índice para a busca. **Sem expiração automática.** Só é trocado na revogação ou na regeneração (decisão 54) |
| 6 | **Revogação é imediata:** o dispositivo revogado perde leitura e ação na próxima requisição. Ações já gravadas não são desfeitas |
| 7 | **Vários dispositivos por empresa**, sem limite de quantidade no MVP |
| 54 | **Cadastro e regeneração no admin.** O admin cadastra o dispositivo com o nome e recebe o primeiro código. "Gerar novo código" no mesmo registro invalida o token atual (o aparelho perde o acesso na hora) e gera um código novo. Isso serve para trocar de aparelho e para reativar um dispositivo revogado. Nome e histórico ficam no mesmo registro |

### Permissões e identidade

| # | Decisão |
|---|---------|
| 8 | **Perfil do dispositivo = perfil de `cook`.** Acessa o que um cozinheiro acessa. Não acessa administração, equipe, configurações da empresa nem escrita de estoque manual |
| 9 | **Leitura não exige PIN nem declaração.** Consultar OPs, lotes, separação, fichas e a lista de cozinheiros para seleção usa só o token do dispositivo |
| 10 | **Ação protegida exige dupla condição:** token de dispositivo ativo **e** PIN de um cozinheiro ativo da mesma empresa, com papel `cook`. O dispositivo sozinho nunca executa ação protegida |
| 11 | **Ações protegidas (com PIN):** conforme a decisão 43 |
| 12 | **Sem sessão de funcionário.** Nenhuma identidade permanece selecionada depois que o diálogo da ação fecha. O PIN é exigido só nas ações da decisão 43 |
| 13 | **Abertura em lote não pede PIN.** Cada preparo vira uma OP. O responsável é o cozinheiro declarado na abertura (decisões 47 e 50) |
| 14 | **Autenticação na própria requisição.** O PIN vai junto com a ação. Não existe token intermediário de autorização nem rota de conferência prévia. A verificação do PIN usa **uma sessão de banco própria**: o contador de erros é incrementado de forma atômica (`UPDATE ... RETURNING`) e recebe commit antes da resposta de erro, para o rollback da ação não desfazê-lo. O PIN é verificado antes de travar a OP ou o lote, e a validade do cozinheiro (decisão 23) é conferida de novo na transação da gravação |
| 15 | **Autor:** o cozinheiro cujo PIN foi validado, ou o declarado nas gravações sem PIN (decisão 50). O `user_id` entra no contexto de ação, e as chaves estrangeiras de autoria continuam apontando só para `users.id` |
| 50 | **Cozinheiro declarado nas gravações sem PIN.** Toda gravação feita no dispositivo sem PIN (abertura, separação, devolução e reimpressão de etiquetas) leva um cozinheiro escolhido na seleção LIFO, sem PIN. `created_by` recebe o declarado, e `device_id` recebe o dispositivo. A declaração vale enquanto o diálogo da ação estiver aberto: várias leituras de QR no mesmo diálogo de separação usam o mesmo declarado, e ao fechar nada permanece (decisão 12). O cozinheiro declarado tem que ser `cook` ativo da empresa e ter PIN cadastrado (decisão 22) |
| 51 | **Rotas próprias do dispositivo** em `/api/v1/operational/...`, com uma lista explícita do que o dispositivo pode chamar (leituras, gravações declaradas e ações protegidas). Elas chamam `production.public`, `inventory.public` e `recipes.public`. Nenhuma rota existente aceita o token do dispositivo |
| 52 | **O app web não muda.** Com sessão de usuário, quem está logado continua sendo o autor de tudo, sem seletor de responsável e sem PIN. Responsável declarado e PIN existem só no dispositivo |

### PIN

| # | Decisão |
|---|---------|
| 16 | **PIN de 4 dígitos numéricos**, guardado como hash com o mesmo algoritmo do hash de senha do `auth`. Nunca em texto puro, na resposta da API ou em logs |
| 17 | **Não é único** na empresa. Cada cozinheiro tem o seu segredo. A identidade vem da seleção do nome seguida do PIN |
| 18 | **Só cozinheiros cadastram e usam PIN.** Admin e estoquista não têm PIN |
| 19 | **Cadastro e troca em "Meu PIN"**, na conta pessoal, só para papel `cook`. A tela não existe no dispositivo |
| 20 | **Troca exige a senha da conta** (reaproveita `verify_user_password`). O PIN atual não é pedido, porque o esquecimento usa o mesmo caminho. Conta com senha provisória precisa trocar a senha antes |
| 21 | **PIN nunca é recuperado, só substituído.** Se a senha for esquecida, o admin gera senha provisória e o PIN atual permanece |
| 22 | **Cozinheiro sem PIN não aparece** como opção de operação nem de declaração. O dispositivo orienta a definir o PIN na conta pessoal |
| 23 | **Validade na hora da ação:** a checagem consulta o banco e confere membro ativo, papel `cook` e empresa ativa. Desativação e troca de papel têm efeito imediato |

### Bloqueio e limites

| # | Decisão |
|---|---------|
| 24 | **Bloqueio progressivo por cozinheiro:** 5 erros seguidos bloqueiam o PIN daquele cozinheiro. O primeiro bloqueio dura **5 minutos**, o segundo seguido **15 minutos** e os seguintes **60 minutos**. O acerto zera erros e escala. Trocar o PIN com a senha da conta remove o bloqueio e zera a escala |
| 25 | **Bloqueio por dispositivo:** **20 erros em 10 minutos** bloqueiam as ações protegidas do aparelho por **10 minutos**. Leitura e gravações declaradas continuam liberadas |
| 26 | **Aviso ao admin:** todo bloqueio, de dispositivo ou de cozinheiro, gera registro no histórico (decisão 31). O painel de dispositivos lista os bloqueios dos **últimos 7 dias**. O histórico é permanente, sem expurgo no MVP |
| 27 | **Contadores persistidos no banco**, para valer entre instâncias e reinícios, gravados em transação própria (decisão 14) |

### Autoria, integridade e histórico

| # | Decisão |
|---|---------|
| 28 | **Regras de negócio de produção e inventário não mudam** (reserva, custo, lote, validade, separação). Mudam a origem do contexto (a dependência nova monta o `SecurityContext` do cozinheiro validado ou declarado), o `device_id` nas gravações e as colunas de dispositivo da OP (decisão 48) _(Revista em 2026-11-30 pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): a OP deixa de reservar e baixar o bruto, a separação sai e entram a leitura e a devolução da etiqueta; decisões 88, 101 e 123. Não implementado.)_ |
| 29 | **Contrato mínimo de leitura** como `Protocol` no `core` (`TenantContext`, com `company_id` e `role`). Os serviços de leitura de `production`, `inventory` e `recipes` passam a tipar esse contrato. `SecurityContext` o satisfaz sem mudar, e o dispositivo lê sem usuário |
| 30 | **`device_id` é preenchido** em `stock_movements` e `inventory_audit_logs` com o id do dispositivo que gravou, com ou sem PIN. Coluna textual, sem chave estrangeira entre módulos. Revoga a decisão 15 do `transactions` (Lote 2C) |
| 31 | **Auditoria própria** em `operational_device_events` (append-only): cadastro, pareamento, novo código, revogação, PIN incorreto, bloqueios de cozinheiro e de dispositivo, troca de PIN e ação protegida (cozinheiro, dispositivo, tipo de ação, id da OP ou do lote) |
| 32 | **Concluir e cancelar usam a trava da OP pendente** (`_lock_pending`). Uma OP encerrada em um dispositivo não pode ser encerrada por outro |

### Frontend e telas

| # | Decisão |
|---|---------|
| 34 | **Modo do dispositivo** é uma área própria, com guarda de rota separada da sessão de usuário. A sessão de cozinheiro nunca é aberta no dispositivo. A casca do dispositivo mostra só o nome do aparelho e o menu do perfil `cook` |
| 35 | **Telas do modo do dispositivo:** visão geral de produção, nova produção (abertura com responsável declarado), detalhe da OP, concluir, cancelar (por insumo não usado e por perda), lotes e validade com descarte, separação e devolução (com declarado), perda de vencidos e fichas em leitura. Nenhuma tela de administração _(Revista em 2026-11-30 pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): saem separação, devolução e perda de vencidos; entram Ler etiqueta e Movimentações, sem quantidade em estoque; decisões 122, 126 e 127. Não implementado.)_ |
| 36 | **Seleção de cozinheiro + teclado de PIN** é um componente compartilhado, usado em todas as ações com PIN. A seleção sem o teclado serve às gravações declaradas. As peças visuais (teclado, campo de PIN, faixa de nomes) ficam em `shared/components/`, só com props e eventos; a composição com serviço e store fica na feature que usa (`features/production`). O teclado na tela aparece só em toque (`pointer: coarse`); no computador, o PIN é digitado no teclado físico |
| 37 | **Responsivo**, sem exigência de tipo de aparelho |
| 38 | **Token do dispositivo em cookie** HttpOnly, `Secure`, `SameSite=None`, com `Path=/api/v1/operational`, no mesmo padrão do refresh. Toda escrita do dispositivo passa pela checagem de origem (`verify_origin`). O cliente HTTP do dispositivo não envia o JWT da sessão e trata 401 como dispositivo não pareado ou revogado, nunca como renovação de sessão |
| 39 | _Substituída pelas decisões 42 e 43._ |
| 40 | **Responsável da OP.** Quem encerra (conclui ou cancela, inclusive por perda) é o responsável final. A escolha na abertura é a declarada, para agilizar. Ver decisão 47 |
| 41 | **Sem indicação de cozinheiro no cabeçalho do dispositivo.** Nenhuma tag ou chip mostra identidade logada. A identidade aparece só no campo "Responsável", depois da ação |
| 42 | **Separação e devolução não pedem PIN.** Mantêm o método atual, sem lote e sem lista pendente. Cada leitura de QR grava na hora, e o desfazer devolve. O autor é o cozinheiro declarado no diálogo, e o `device_id` registra o aparelho (decisões 30 e 50) _(Revista em 2026-11-30 pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): a separação sai; leitura e devolução da etiqueta pedem nome e PIN uma vez por diálogo; decisões 96, 101 e 124. Não implementado.)_ |
| 43 | **Ações com PIN:** concluir OP, cancelar OP (por insumo não usado e por perda, o "Registrar perda" da produção), descarte de lote e perda de vencidos. Abertura, separação, devolução e reimpressão de etiquetas levam declarado sem PIN. Leitura, consulta e navegação não pedem nada _(Revista em 2026-11-30 pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): leitura, devolução, sobra e perda declarada do bruto passam a pedir PIN; saem separação, devolução e perda de vencidos do separado; decisões 96, 101, 105 e 124. Não implementado.)_ |
| 44 | **Ordem LIFO na seleção, por dispositivo.** O cozinheiro selecionado por último aparece primeiro. Quem nunca foi selecionado no aparelho vem depois, em ordem alfabética. A ordem é guardada no servidor, em uma linha por dispositivo e cozinheiro, e não se reordena com a tela aberta. "Selecionado" significa escolhido em qualquer gravação, declarada ou com PIN |
| 45 | **Diálogo em etapas, sem modais empilhados.** A identificação é a segunda etapa do próprio diálogo da ação. A seleção mostra uma faixa com os três primeiros da ordem LIFO e um botão "Outros" para a grade completa, dentro do mesmo diálogo. Ao voltar, os dados do formulário são preservados. O foco vai para o primeiro campo da nova etapa, e a mudança é anunciada a leitores de tela |
| 46 | **Separação mantém o método atual.** A única mudança de fluxo é a escolha do declarado no diálogo (decisão 50). A separação por insumo sem lote, com distribuição automática pela validade, foi descartada _(Revista em 2026-11-30 pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md): a separação sai; decisão 101. Não implementado.)_ |
| 47 | **Responsável com encerramento autenticado.** Na abertura, o cozinheiro declara o responsável, sem PIN (`created_by`). Na conclusão ou no cancelamento, quem confirma com PIN é o responsável final (`closed_by`). A seleção vem pré-marcada com quem abriu e pode ser trocada na hora |
| 48 | **Um campo "Responsável" na OP**, na lista e no detalhe: mostra `closed_by` quando a OP está encerrada e `created_by` quando está pendente. Não há tabela de histórico de responsáveis. A OP ganha `opened_device_id` e `closed_device_id` (colunas nulas, vazias nas OPs do app web). A troca entre quem abriu e quem encerrou fica no histórico de eventos (decisão 31) |
| 49 | **Divergência em relação ao documento de origem, registrada e confirmada pelo usuário em 2026-11-12.** O documento exige PIN em toda operação protegida, inclusive na abertura e na separação (seções 2.2, 2.3 e 3.3). Este acordo remove o PIN da abertura, da separação e da devolução (que passam a ter cozinheiro declarado) e mantém o PIN nas ações de encerramento, cancelamento e perda, pelo fluxo da cozinha |
| 53 | **Perda de vencidos é por lote**, como hoje: um diálogo e um PIN por lote vencido. Sem rota em lote no MVP |

### Decisões substituídas

| Número | Substituída por | Motivo |
|--------|-----------------|--------|
| 33 | 48 | Autoria da OP passou a ser descrita na decisão 48 |
| 39 | 42 e 43 | Separação e devolução saíram das ações com PIN |

---

## 3. Consequências

| Área | Consequência |
|------|--------------|
| `core` | `Protocol` `TenantContext` (decisão 29) |
| `auth` | Sem mudança em `SecurityContext`, `get_security_context` ou `verify_user_password`. O `operational` reaproveita o hash de senha e o padrão de cookie pelo `auth.public` |
| `production` | Serviços de leitura tipam `TenantContext`. Abertura, conclusão e cancelamento recebem o contexto do cozinheiro declarado ou validado e o `device_id`. Colunas `opened_device_id` e `closed_device_id`. "Responsável" derivado (decisão 48). Rotas atuais intactas |
| `inventory` | `device_id` no livro-razão e na auditoria. Leituras tipam `TenantContext`. Separação, devolução e reimpressão recebem o contexto do declarado. Descarte e perda de vencidos recebem o do validado |
| `recipes` | Leitura tipa `TenantContext` |
| `transactions` | Revoga a decisão 15 do Lote 2C |
| Banco | `operational_devices`, `operational_pairing_codes`, `operational_pairing_attempts` (por IP), `operational_device_events`, contadores de bloqueio do cozinheiro e do dispositivo, ordem LIFO por dispositivo e colunas de dispositivo na OP. Uma migração por spec |
| Infra | O limite por IP exige confiar no `X-Forwarded-For` do proxy do Render (`--proxy-headers` e `--forwarded-allow-ips` no Uvicorn), senão todo pedido parece vir do mesmo IP. O cookie entre domínios tem o mesmo risco do refresh em navegadores que bloqueiam cookie de terceiros |
| Frontend | Área do dispositivo com guarda própria, cliente com cookie e sem renovação de sessão, "Meu PIN" na conta pessoal, componente de identificação com e sem PIN, e diálogos em etapas |
| Testes | Dupla exigência, PIN incorreto com contador gravado apesar do rollback, bloqueio progressivo do cozinheiro, bloqueio do dispositivo, desativação e troca de papel com efeito imediato, revogação, novo código invalidando token, pareamento expirado, reutilizado e por IP, conclusão concorrente, declarado sem PIN cadastrado, `device_id` nas movimentações |

---

## 4. Endpoints (rascunho para as specs de backend)

Prefixo `/api/v1/operational`. Formatos finais nas specs, seguindo `rules/api-contract.md`.

| Método | Rota | Quem chama | Função |
|--------|------|------------|--------|
| POST | `/devices` | admin (sessão) | Cadastra o dispositivo com nome e devolve o primeiro código |
| GET | `/devices` | admin (sessão) | Lista dispositivos, com status e `last_seen_at` |
| POST | `/devices/{id}/pairing-code` | admin (sessão) | Gera novo código e invalida o token atual (decisão 54) |
| POST | `/devices/{id}/revoke` | admin (sessão) | Revoga dispositivo |
| GET | `/devices/alerts` | admin (sessão) | Bloqueios dos últimos 7 dias |
| POST | `/pair` | aparelho (código) | Troca o código pelo cookie do dispositivo |
| GET | `/device` | dispositivo | Dados do próprio aparelho (nome, status), usado pela guarda de rota |
| GET | `/operators` | dispositivo | Cozinheiros ativos com PIN cadastrado (nome e id), na ordem LIFO |
| PUT | `/me/pin` | cozinheiro (sessão + senha) | Cadastra ou troca o PIN |
| GET | leituras de produção, lotes, separação e fichas | dispositivo | Lista explícita na spec 03 |
| POST | abertura, separação, devolução, reimpressão | dispositivo + `operator_id` declarado | Sem PIN (decisão 50) |
| POST | conclusão, cancelamento, descarte, perda de vencidos | dispositivo + `operator_id` + `pin` | Ação protegida (decisão 43) |

Erros novos (códigos em inglês, mensagens em PT-BR). Um 401 do dispositivo nunca dispara renovação de sessão (decisão 38).

| Código | Status | Quando | `details` |
|--------|--------|--------|-----------|
| `INVALID_PAIRING_CODE` | 400 | Código inexistente, expirado ou já usado (mensagem única) | — |
| `PAIRING_BLOCKED` | 423 | Limite por IP ou global do pareamento | `locked_until` |
| `DEVICE_NOT_PAIRED` | 401 | Sem cookie ou token desconhecido | — |
| `DEVICE_REVOKED` | 401 | Dispositivo revogado | — |
| `DEVICE_BLOCKED` | 423 | Bloqueio do dispositivo (decisão 25) | `locked_until` |
| `INVALID_PIN` | 403 | PIN errado | `remaining_attempts` |
| `OPERATOR_BLOCKED` | 423 | Bloqueio do cozinheiro (decisão 24) | `locked_until` |
| `OPERATOR_NOT_ALLOWED` | 403 | Cozinheiro inativo, sem papel `cook` ou de outra empresa | — |
| `PIN_NOT_SET` | 403 | Cozinheiro sem PIN cadastrado | — |

---

## 5. Specs

Série de 21 specs em 8 módulos: cada mudança de módulo fica numa spec desse módulo (skill `spec` §2.4), e o [roteiro](../../specs/operational/ROTEIRO-IMPLEMENTACAO.md) dá a ordem única. Uma branch para a série (`feat/operational-device`), um commit por spec concluída e um único PR para `develop` no fim. Devolução com tela própria e design para celular ficam fora desta série.

| Passo | Spec | Escopo | Camada |
|-------|------|--------|--------|
| 1 | CORE-02 | `TenantContext`, segredo do pareamento, cookie do aparelho, IP real atrás do proxy | Backend |
| 2 | Auth 17 | `verify_origin`, hash de senha e membro apto no `auth/public.py` | Backend |
| 3 | Operational 01 | Dispositivo, cadastro com nome, código (HMAC), pareamento com cookie, limite por IP, revogação, novo código, eventos | Backend |
| 4 | Operational 02 | PIN, verificação em sessão própria, bloqueio progressivo e do aparelho, alertas | Backend |
| 5 | Transactions 15 | `device_id` no livro-razão e na auditoria | Backend |
| 6 | Inventory 22 | Leituras por `TenantContext` e `device_id` nas gravações do aparelho | Backend |
| 7 | Tech-spec 15 | Leituras de fichas por `TenantContext` | Backend |
| 8 | Production 17 | Leituras por `TenantContext`, colunas de dispositivo, `responsible_name` | Backend |
| 9 | Operational 03 | Rotas de leitura do aparelho, `GET /device`, `GET /operators` com LIFO | Backend |
| 10 | Operational 04 | Rotas de gravação declarada | Backend |
| 11 | Operational 05 | Rotas de ação protegida | Backend |
| 12 | UI 11 | `PinInput`, `PinPad` | Frontend |
| 13 | UI 12 | `OperatorStrip`, `OperatorGrid` | Frontend |
| 14 | UI 13 | `DeviceLayout` | Frontend |
| 15 | NAV-02 | Cliente HTTP do aparelho e rota-mãe `/dispositivo` | Frontend |
| 16 | Operational 06 | Administração de dispositivos | Frontend |
| 17 | Operational 07 | Meu PIN | Frontend |
| 18 | Operational 08 | Pareamento, desativado e guarda do aparelho | Frontend |
| 19 | Production 18 | "Responsável" no app e formulários de ação reutilizáveis | Frontend |
| 20 | Tech-spec 16 | Fichas em leitura no aparelho | Frontend |
| 21 | Production 19 | Produção no aparelho: telas, identificação e diálogos | Frontend |

As telas de produção e de fichas do aparelho ficam em `features/production` e `features/recipes`, porque uma feature não importa componentes de outra (`rules/frontend-architecture.md`; decidido com o usuário em 2026-11-13).

---

## 6. Pontos pendentes

| # | Ponto | Situação | Spec |
|---|-------|----------|------|
| P1 | Autenticação na própria requisição (decisão 14) | Confirmado, com contador em sessão própria | 02, 05 |
| P2 | Números de bloqueio e de pareamento (decisões 4, 24 e 25) | Confirmado. Teto global do pareamento fechado na spec | 01, 02 |
| P3 | `name` obrigatório no dispositivo (decisão 3) | Aceito, informado no cadastro pelo admin | 01 |
| P4 | Armazenamento do token no navegador do dispositivo | Fechado: cookie HttpOnly (decisão 38) | 01, 08, NAV-02 |
| P5 | Gravar `device_id` de abertura e de encerramento na OP | Aceito, em colunas nulas | Production 17 |
| P6 | Leitura de estoque no dispositivo: seguir o que `cook` já tem | Aceito | 03, Production 19 |
| P7 | Aviso ao admin só no painel no MVP | Aceito, com bloqueios dos dois tipos | 02, 06 |
| P8 | Recuperação de senha por e-mail segue pós-MVP. Esquecimento depende do reset do admin | Aceito | 07 |
| P9 | Tela própria para devolução em lote | Adiada | — |
| P10 | Design para celular da conta pessoal e do modo do dispositivo | Adiado | — |
| P11 | Recusar PIN trivial (0000, 1234) e PIN com pepper (HMAC) | Fora do MVP, avaliado na revisão 1 | — |
| P12 | Admin apagar o PIN de um cozinheiro (PIN vazado) | Fora do MVP. Hoje o caminho é desativar o membro ou o cozinheiro trocar o PIN | — |

---

## 7. Fora do escopo

- **Offline** em qualquer forma, incluindo validação local de PIN e fila de sincronização.
- **Atribuição de tarefas** a cozinheiros. O modo registra quem executa, não quem recebe a tarefa.
- **PIN para admin ou estoquista.**
- **Recuperação de senha por e-mail**, pós-MVP em `auth`.
- **Múltiplas empresas por dispositivo.**
- **Aprovação de cancelamento ou perda** por outro cozinheiro ou admin.
- **Determinação automática de culpa** por perda. O registro identifica quem declarou, não quem causou.
- **Identificação biométrica, crachá, QR ou NFC** para o cozinheiro.
- **Tipo de aparelho** como campo do cadastro.
- **Separação por insumo sem lote** com distribuição automática pela validade.
- **Responsável declarado ou PIN no app web** (decisão 52).
- **Troca de responsável com a OP pendente** e tabela de histórico de responsáveis.
- **Perda de vencidos em lote** (decisão 53).

---

## 8. Previews

Os previews cobriam as telas de referência: produções no app e no dispositivo, pareamento e Meu PIN, descarte e perda de vencidos, e responsável e PIN, incluindo os estados de PIN incorreto, cozinheiro bloqueado e dispositivo bloqueado. Eram referência visual e de fluxo; a implementação segue a organização do sistema. Os arquivos (HTML e SVG) foram removidos do repositório em 2026-12-21; as decisões de tela estão neste acordo e nas specs.
