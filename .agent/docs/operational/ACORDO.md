# Acordo — `operational` (Dispositivo Operacional e Modo Operacional)

_Última atualização: 2026-11-11 · Status: **fechado** (2026-11-11), com os pontos da seção 6 ainda em aberto para confirmação antes da spec correspondente. Specs ainda não escritas (pedido do usuário). Implementação não iniciada._

Registra o planejamento do Modo Operacional: um Dispositivo Operacional cadastrado pelo admin permite que vários cozinheiros usem o mesmo aparelho, com identificação individual por PIN de 4 dígitos em cada ação protegida. As specs vão citar as decisões pelo número.

**Origem:** o documento "RistoApp — Modo Operacional Compartilhado" (versão final para validação, uploaded em 2026-11-11) foi discutido por partes e reduzido ao escopo abaixo. Onde o escopo final diverge do documento, a diferença está registrada na decisão correspondente.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| Documento "Modo Operacional Compartilhado" (2026-11-11) | Identificação por PIN, abertura em lote, conclusão e cancelamento por outro cozinheiro, perda sem culpa automática, recuperação de PIN, offline (removido), matriz de cenários e critérios de aceite |
| [`../team/PREOCUPACOES-OPERACIONAIS.md`](../team/PREOCUPACOES-OPERACIONAIS.md) | Discussão anterior: solução A (aparelho confiável + PIN), recomendada como direção. Este acordo a detalha e a reduz |
| [`../auth/SUMMARY.md`](../auth/SUMMARY.md), [`../../specs/auth/README.md`](../../specs/auth/README.md) | Login, sessões, `SecurityContext` por JWT, reautenticação por senha (Auth 16), recuperação de senha pós-MVP |
| [`../team/`](../team/) e Team 03 | `reset_temporary_password`, `set_member_active`, `update_member_role` (membros, papéis, desativação) |
| [`../production/process/ACORDO.md`](../production/process/ACORDO.md) | Autoria da OP (`created_by`, `closed_by`, nomes em snapshot), trava da OP pendente na conclusão (`_lock_pending`), papéis de produção |
| [`../inventory/ACORDO.md`](../inventory/ACORDO.md) (decisão 15) e [`../transactions/ACORDO.md`](../transactions/ACORDO.md) (decisão 15, Lote 2C) | `device_id` vazio em `stock_movements` e na auditoria; o `transactions` cortou o identificador de dispositivo na fase |
| Código | `auth/dependencies.py` (`SecurityContext`, `get_security_context`), `auth/public.py`, `auth/credentials.py` (`verify_user_password`), `inventory/database/model.py` (`AuditMixin`, `StockMovement.device_id`), `production/database/model.py`, `production/services/closing.py`, `production/services/opening.py`, `frontend/src/shared/api/client.ts` |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | `SecurityContext` tem `user_id`, `company_id`, `role` e `name`, e é montado só a partir do JWT, sem consulta ao banco. Papel e status só mudam na próxima renovação | `auth/dependencies.py` |
| F2 | `AuditMixin.created_by` e `production_orders.closed_by` são chaves estrangeiras obrigatórias para `users.id`. Os nomes são copiados em `*_name` | `core/database/base.py`, `production/database/model.py` |
| F3 | Os serviços de produção e de inventário recebem `SecurityContext` e não lêem o token diretamente. Leituras usam `company_id` e `role` | `production/services/*.py`, `inventory/services/ledger.py` |
| F4 | `verify_user_password` já valida senha, usuário ativo, vínculo ativo, empresa ativa e ausência de senha provisória | `auth/credentials.py` |
| F5 | `device_id` existe e está vazio em `stock_movements` e na auditoria de inventário (`VARCHAR(100)`) | `inventory/database/model.py` |
| F6 | O frontend só envia `Authorization: Bearer <JWT>` e as guardas de rota exigem sessão de usuário | `frontend/src/shared/api/client.ts`, `features/auth/route.ts` |
| F7 | Não existe conceito de dispositivo. `device_info` guarda o User-Agent dos refresh tokens e não identifica aparelho | `auth/database/model.py` |
| F8 | O cozinheiro já abre, conclui e cancela OPs; apenas a identificação de quem faz a ação é o que muda | `production/services/*.py` |

---

## 2. Decisões

### Entidade e pareamento

| # | Decisão |
|---|---------|
| 1 | **Nome do módulo: `operational`.** No backend, `modules/operational/`, com `public.py`. No frontend, `features/operational/`. Corrige a sugestão `operational-device` do levantamento anterior, porque nomes de módulo Python não aceitam hífen |
| 2 | **Dispositivo Operacional é uma entidade própria** (tabela `operational_devices`). Não é usuário, não tem linha em `users` nem papel próprio, e nunca aparece como autor. Pode ser tablet, celular, computador ou monitor. O sistema não guarda tipo: o aparelho é identificado pelo nome |
| 3 | **Campos mínimos:** `id`, `company_id`, `name` (obrigatório, para o admin identificar o local, ex.: "bancada quente"), `status` (`active` ou `revoked`), `token_hash`, `paired_by`, `paired_at`, `revoked_by`, `revoked_at`. Auditoria em `created_by` e `created_at` pelo `AuditMixin` |
| 4 | **Pareamento:** o admin gera um código de pareamento no painel. O código vale **10 minutos**, é de **uso único** e é guardado só como hash. Após **5 tentativas erradas** no mesmo código, ele é invalidado |
| 5 | **Token do dispositivo:** emitido na troca do código. **Sem expiração automática.** É guardado só como hash no servidor. Só é trocado se o admin revogar o dispositivo ou regenerar o pareamento |
| 6 | **Revogação é imediata:** o dispositivo revogado perde toda leitura e toda ação na próxima requisição. Ações em andamento no momento da revogação já gravadas não são desfeitas |
| 7 | **Vários dispositivos por empresa**, sem limite de quantidade no MVP |

### Permissões e identidade

| # | Decisão |
|---|---------|
| 8 | **Perfil do dispositivo = perfil de `cook`.** O aparelho acessa só o que um cozinheiro acessa: produção, fichas e leitura de estoque na forma que `cook` já tem. Não acessa telas de administração, equipe, configurações da empresa nem escrita de estoque manual |
| 9 | **Leitura não exige PIN.** Consultar OPs, fichas e a lista de cozinheiros para seleção é liberado pelo token do dispositivo |
| 10 | **Ação protegida exige dupla condição:** token de dispositivo ativo **e** PIN de um cozinheiro ativo da mesma empresa com papel `cook`. Um dispositivo sozinho nunca executa ação protegida |
| 11 | **Ações protegidas:** abrir pedido de produção (lote), concluir OP, cancelar por insumo não usado, registrar perda, separar insumo e devolver (decisão 39) |
| 12 | **Sem sessão de funcionário.** Nenhuma identidade permanece selecionada depois da ação. Revisada pelas decisões 42 e 43: o PIN passa a ser exigido só nas ações listadas na decisão 43 |
| 13 | **Abertura em lote:** cada preparo vira uma OP. A abertura não pede PIN; o responsável provisório é o selecionado na abertura (decisão 47) |
| 14 | **Autenticação na própria requisição.** O PIN é enviado junto com a ação e verificado na mesma transação da gravação. Não existe token intermediário de autorização. Isto simplifica a versão anterior do levantamento, que previa uma autorização de uso único. Ver ponto pendente P1 |
| 15 | **Quem é o autor:** o cozinheiro cujo PIN foi validado. O `user_id` desse cozinheiro entra no contexto de ação, e as chaves estrangeiras de autoria continuam apontando só para `users.id` |

### PIN

| # | Decisão |
|---|---------|
| 16 | **PIN de 4 dígitos numéricos**, guardado como hash com o mesmo algoritmo do hash de senha do `auth`. Nunca em texto puro, nunca na API de resposta ou em logs |
| 17 | **Não é único** na empresa. Cada cozinheiro tem o seu segredo, e a identidade é dada pela seleção do nome seguida do PIN |
| 18 | **Só cozinheiros cadastram e usam PIN.** Admin e estoquista não têm PIN |
| 19 | **Cadastro e troca nas configurações da conta pessoal** ("Meu PIN"), disponível só para quem tem papel `cook`. A tela não existe no dispositivo |
| 20 | **Troca exige a senha da conta** (reaproveita `verify_user_password`). O PIN atual não é pedido, porque o caso de esquecimento usa o mesmo caminho |
| 21 | **PIN nunca é recuperado**, apenas substituído. Se a senha for esquecida, o admin gera senha provisória (`reset_temporary_password`), e o PIN atual **permanece**, porque ele é independente da senha |
| 22 | **PIN obrigatório para operar:** cozinheiro sem PIN cadastrado não aparece como opção de operação. O dispositivo mostra a orientação de definir o PIN na conta pessoal |
| 23 | **Validade na hora da ação:** a checagem consulta o banco e confere membro ativo, papel `cook` e empresa ativa. Desativação ou troca de papel tem efeito imediato, sem depender da renovação do JWT |

### Bloqueio e limites

| # | Decisão |
|---|---------|
| 24 | **Bloqueio por funcionário:** 5 erros seguidos bloqueiam o PIN daquele cozinheiro por **5 minutos**. O acerto zera a contagem. Trocar o PIN com a senha da conta zera o bloqueio |
| 25 | **Bloqueio por dispositivo:** **20 erros em 10 minutos** bloqueiam as ações daquele dispositivo por **10 minutos**. Leitura continua liberada |
| 26 | **Aviso ao admin:** cada bloqueio de dispositivo gera registro no histórico e aviso no painel do admin |
| 27 | **Contagem persistida no banco**, para valer entre instâncias e reinícios. Não usa memória do processo |

### Autoria, integridade e histórico

| # | Decisão |
|---|---------|
| 28 | **Serviços de produção e de inventário não mudam de lógica.** Só a origem do contexto muda: a dependência nova monta o `SecurityContext` do cozinheiro validado pelo PIN |
| 29 | **Serviços de leitura passam a tipar um contrato mínimo** (`company_id` e `role`), e não `SecurityContext`. Com isso, o dispositivo lê sem usuário, e `SecurityContext` do `auth` não muda. Esta é a opção (b) recomendada no levantamento |
| 30 | **`device_id` é preenchido** em `stock_movements` e em `inventory_audit_logs` com o id do Dispositivo Operacional que executou a ação. Isto **revoga** a decisão 15 do `transactions` (Lote 2C), que cortou o identificador na fase |
| 31 | **Auditoria própria** em `operational_device_events` (append-only): pareamento, revogação, PIN incorreto, bloqueio de PIN, bloqueio de dispositivo, troca de PIN e ação protegida (cozinheiro + dispositivo + tipo de ação + id da OP ou do pedido) |
| 32 | **A conclusão continua usando a trava da OP pendente** (`_lock_pending`). Uma OP encerrada em um dispositivo não pode ser encerrada por outro |
| 33 | **Campos de autoria da OP** continuam os atuais: `created_by`/`created_by_name` na abertura, `closed_by`/`closed_by_name` no encerramento (conclusão ou cancelamento). Não criamos coluna nova de autor de cancelamento |

### Frontend e telas

| # | Decisão |
|---|---------|
| 34 | **Modo do dispositivo** é uma área própria, com guarda de rota separada da sessão de usuário. A sessão de cozinheiro nunca é aberta no dispositivo |
| 35 | **Telas no modo do dispositivo:** visão geral de produção, nova produção (com lote), detalhe da OP, concluir, cancelar e registrar perda, fichas em leitura. Nenhuma tela de administração |
| 36 | **Seleção de cozinheiro + teclado de PIN** é um componente compartilhado, reaproveitado em todas as ações protegidas, com o mesmo comportamento da seção 10.5 do documento de origem: sem seleção ou com credencial inválida, a confirmação não é habilitada |
| 37 | **Responsivo**, sem exigência de tipo de aparelho |
| 38 | **Cliente HTTP do dispositivo** envia o token do dispositivo em cabeçalho próprio e não usa o JWT da sessão |
| 39 | **Separar insumo e devolver** são ações protegidas por PIN, como as demais de estoque da produção. Movimentam estoque e têm autor, por isso entram na lista da seção 2 |
| 40 | **Responsável da OP (revisada pela decisão 47).** Quem encerra (conclui, cancela ou declara perda) é o responsável final. A escolha feita na abertura é apenas um responsável provisório, para agilizar o reconhecimento. Ver decisão 47 para os campos |
| 41 | **Sem indicação de cozinheiro no cabeçalho do dispositivo.** Nenhuma tag ou chip mostra identidade logada. A identidade aparece só na coluna de autoria, depois da ação |
| 42 | **Separação e devolução não pedem PIN, e não há separação em lote** (revisada em 2026-11-12, opção A). Cada leitura de QR grava a porção na hora, como no app atual, e o desfazer devolve. Não existe lista pendente nem endpoint de lote de separação. O registro de quem separou é o dispositivo (decisão 30) |
| 43 | **Ações com PIN:** concluir OP, **todo tipo de cancelamento** (por insumo não usado e por perda), registrar perda, descarte de lote e perda de vencido. Para perda, o cozinheiro seleciona o nome e confirma o PIN. Abertura, separação, devolução, leitura, consulta, navegação e reimpressão de etiquetas não pedem PIN |
| 44 | **Ordem LIFO na seleção de cozinheiros, por dispositivo.** O cozinheiro selecionado por último aparece primeiro. Quem nunca foi selecionado no dispositivo vem depois, em ordem alfabética. A ordem é guardada no servidor, em uma linha por dispositivo e cozinheiro, e não se reordena enquanto a tela está aberta. "Selecionado" significa escolhido como responsável na abertura ou no encerramento (decisão 47). Antes, era o pendente de definição, agora resolvido |
| 46 | **Separação por insumo e quantidade, sem lote.** O cozinheiro escolhe o insumo e a quantidade. O sistema distribui a quantidade pelos lotes que vencem primeiro (PVPS), sem pedir lote. O caminho por etiqueta (QR ou código da porção) continua existindo para leitura física, gravando porção a porção (decisão 42). Exige endpoint novo: a separação hoje aceita um lote ou o saldo sem lote, não a distribuição automática |
| 47 | **Responsável da OP com histórico.** Na abertura, o cozinheiro seleciona o responsável provisório, sem PIN, para agilizar. O campo "Aberta por" registra quem foi selecionado, como declarado. Na conclusão, cancelamento ou perda, quem confirma com PIN é o responsável final, pré-selecionado com o provisório, que pode ser trocado na hora. Cada troca gera um evento no histórico com data e horário. A OP guarda o histórico completo de responsáveis, e nenhum registro é sobrescrito |
| 48 | **Campos de autoria da OP:** "Aberta por (declarado)", "Encerrada por (autenticado)" e "Responsável atual", que é o final após o encerramento. Histórico de responsáveis em tabela própria, append-only |
| 49 | **Divergência em relação ao documento de origem, registrada.** O documento "Modo Operacional Compartilhado" exige PIN em toda operação protegida, inclusive na abertura (seções 2.2, 2.3 e 3.3). Este acordo remove o PIN da abertura e da separação, pelos motivos de fluxo da cozinha, e mantém o PIN nas ações de encerramento e de perda. Confirmado pelo usuário em 2026-11-12 |
| 45 | **Um diálogo em etapas, sem modais empilhados.** A identificação do cozinheiro acontece como segunda etapa do próprio diálogo da ação (conclusão, cancelamento, perda). A seleção mostra uma faixa com os três primeiros da ordem LIFO e um botão "Outros" para a grade completa. Ao voltar, os dados do formulário são preservados. Foco vai para o primeiro campo da nova etapa, e a mudança é anunciada a leitores de tela |

---

## 3. Consequências

| Área | Consequência |
|------|--------------|
| `auth` | Sem mudança em `SecurityContext`, `get_security_context`, `verify_user_password` ou nos membros. Só reaproveitamento |
| `production` | Rotas de ação recebem a dependência nova. Serviços de leitura trocam a tipagem de `SecurityContext` para o contrato mínimo. Lógica de abertura, conclusão e cancelamento não muda |
| `inventory` | Preenchimento de `device_id` no livro-razão e na auditoria. Serviços de leitura trocam a tipagem, pelo mesmo motivo |
| `transactions` | Revoga a decisão 15 do Lote 2C |
| `recipes` | Leitura trocada para o contrato mínimo |
| Banco | Tabelas novas: `operational_devices`, `operational_pairing_codes`, `operational_device_events`, e contadores de bloqueio. Uma migração por spec |
| Frontend | Área nova com guarda própria, cliente com cabeçalho de dispositivo, tela "Meu PIN" na conta pessoal e um componente de identificação |
| Testes | Casos de dupla exigência, PIN incorreto, bloqueio por funcionário e por dispositivo, desativação e troca de papel com efeito imediato, revogação, pareamento expirado e reutilizado, lote com uma só verificação, conclusão concorrente |

---

## 4. Endpoints (rascunho para a spec de backend)

Prefixo `/api/operational`. Nomes e formatos finais serão definidos nas specs e seguem `rules/api-contract.md`.

| Método | Rota | Quem chama | Função |
|--------|------|------------|--------|
| POST | `/devices/pairing-codes` | admin (sessão) | Gera código de pareamento |
| POST | `/devices/pair` | dispositivo (código) | Troca código por token |
| GET | `/devices` | admin (sessão) | Lista dispositivos |
| POST | `/devices/{id}/revoke` | admin (sessão) | Revoga dispositivo |
| POST | `/devices/{id}/regenerate` | admin (sessão) | Gera novo token |
| GET | `/operators` | dispositivo | Lista cozinheiros ativos com PIN cadastrado (nome e id) |
| PUT | `/me/pin` | cozinheiro (sessão + senha) | Cadastra ou troca o PIN |
| POST | `/actions/verify-pin` | dispositivo | Teste de PIN para a tela (sem efeito, não conta como ação) |
| — | rotas de produção existentes | dispositivo + PIN | Recebem `operator_id` e `pin` no corpo e usam a dependência nova |

Erros novos (códigos em inglês, mensagens de usuário em PT-BR): `INVALID_PAIRING_CODE`, `PAIRING_CODE_EXPIRED`, `DEVICE_REVOKED`, `DEVICE_BLOCKED`, `OPERATOR_BLOCKED`, `INVALID_PIN`, `OPERATOR_NOT_ALLOWED`, `PIN_NOT_SET`.

---

## 5. Mapeamento das specs

Uma branch para a série, um commit por spec concluída e um único PR para `develop` no fim (regra de séries).

| Spec | Escopo | Tamanho | Depende de |
|------|--------|---------|------------|
| Operational 01 | Entidade `operational_devices`, pareamento, token, revogação, telas do admin, auditoria de pareamento | Médio | — |
| Operational 02 | PIN: hash, cadastro e troca em `PUT /me/pin`, verificação, limites por funcionário e por dispositivo, contadores, aviso ao admin | Médio | 01 |
| Operational 03 | Dependência de ação (dispositivo + PIN), contrato mínimo de leitura em `production`, `inventory` e `recipes`, `device_id` em movimentações e auditoria | Médio | 01, 02 |
| Operational 04 | Integração com `production`: abertura em lote, conclusão, cancelamento e perda com autoria do cozinheiro validado | Pequeno | 03 |
| Operational 05 | Tela "Meu PIN" na conta pessoal | Pequeno | 02 |
| Operational 06 | Modo do dispositivo no navegador: guarda, cliente com token, tela de seleção e teclado de PIN, telas de produção | Grande | 03, 04 |

A ordem da série segue as dependências. Specs 04 e 05 podem sair em paralelo depois de 03.

---

## 6. Pontos pendentes

Não bloqueiam o acordo. Em 2026-11-12, P1 e P3 a P8 foram aceitos com as recomendações; P2 (números de bloqueio e de pareamento) ainda aguarda confirmação.

| # | Ponto | Recomendação | Spec |
|---|-------|--------------|------|
| P1 | Simplificação da decisão 14: remover o token intermediário de autorização e autenticar na própria requisição | **Confirmado em 2026-11-12.** Decisão 14 vale como está | 03 |
| P2 | Números de bloqueio (5 erros/5 min por funcionário, 20 erros/10 min por dispositivo) e de pareamento (10 min, 5 tentativas) | Confirmar ou ajustar | 02, 01 |
| P3 | Campo `name` do dispositivo obrigatório | Sim | 01 |
| P4 | Armazenamento do token no navegador do dispositivo (ex.: IndexedDB ou localStorage, como no login atual) | Revisar em conjunto com a equipe antes da spec 06 | 06 |
| P5 | Preencher `device_id` também na OP (dispositivo que abriu e que encerrou) | Sim, em duas colunas nulas na OP | 04 |
| P6 | Leitura de estoque no dispositivo: `cook` já lê estoque hoje? Se não, o dispositivo não lê | Seguir o que `cook` já tem, sem ampliar | 06 |
| P7 | Entrega do aviso ao admin: só painel, ou também e-mail | Só painel no MVP | 02 |
| P8 | Recuperação de senha por e-mail continua pós-MVP. O caso "esqueci a senha" depende do reset do admin | Confirmar | 05 |

---

## 7. Fora do escopo (registrado)

- **Offline** em qualquer forma, incluindo validação local de PIN e fila de sincronização.
- **Atribuição de tarefas** a cozinheiros. O modo registra quem executa, não quem recebe a tarefa.
- **PIN para admin ou estoquista.**
- **Recuperação de senha por e-mail**, que segue pós-MVP em `auth`.
- **Múltiplas empresas por dispositivo.**
- **Aprovação de cancelamento ou perda** por outro cozinheiro ou admin.
- **Determinação automática de culpa** por perda. O registro identifica quem declarou, não quem causou.
- **Dispositivo com identificação biométrica, crachá, QR ou NFC.**
- **Tipo de aparelho** como campo do cadastro.
