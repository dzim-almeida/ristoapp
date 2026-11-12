# Acordo — `operational` (Dispositivo Operacional e Modo Operacional)

_Última atualização: 2026-11-12 · Status: **fechado** (versão consolidada). Specs ainda não escritas. Implementação não iniciada._

Planeja o Modo Operacional: um Dispositivo Operacional cadastrado pelo admin permite que vários cozinheiros usem o mesmo aparelho na cozinha. A identificação individual acontece por PIN de 4 dígitos, só nas ações que alteram estoque de forma irreversível ou que definem responsabilidade. As specs citam as decisões pelo número. As telas de referência estão em [`previews/`](./previews/README.md).

**Origem:** o documento "RistoApp — Modo Operacional Compartilhado" (versão final para validação, 2026-11-11) foi discutido por partes e reduzido ao escopo abaixo. A divergência em relação a ele está registrada na decisão 49.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| Documento "Modo Operacional Compartilhado" (2026-11-11) | Identificação por PIN, abertura em lote, conclusão e cancelamento por outro cozinheiro, perda sem culpa automática, recuperação de PIN, offline (removido), matriz de cenários |
| [`../team/PREOCUPACOES-OPERACIONAIS.md`](../team/PREOCUPACOES-OPERACIONAIS.md) | Discussão anterior: solução A (aparelho confiável + PIN). Este acordo a detalha e reduz |
| [`../auth/SUMMARY.md`](../auth/SUMMARY.md) | Login, sessões, `SecurityContext` por JWT, reautenticação por senha (Auth 16), recuperação de senha pós-MVP |
| [`../team/`](../team/) (Team 03) | `reset_temporary_password`, `set_member_active`, `update_member_role` |
| [`../production/process/ACORDO.md`](../production/process/ACORDO.md) | Autoria da OP, trava da OP pendente na conclusão (`_lock_pending`), papéis de produção |
| [`../inventory/ACORDO.md`](../inventory/ACORDO.md) (decisão 15) e [`../transactions/ACORDO.md`](../transactions/ACORDO.md) (decisão 15) | `device_id` vazio em `stock_movements` e na auditoria |
| Código | `auth/dependencies.py`, `auth/public.py`, `auth/credentials.py`, `inventory/database/model.py`, `production/database/model.py`, `production/services/closing.py`, `production/services/opening.py`, `frontend/src/shared/api/client.ts` |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | `SecurityContext` tem `user_id`, `company_id`, `role` e `name`, e é montado só a partir do JWT, sem consulta ao banco. Papel e status só mudam na próxima renovação | `auth/dependencies.py` |
| F2 | `AuditMixin.created_by` e `production_orders.closed_by` são chaves estrangeiras obrigatórias para `users.id`. Os nomes são copiados em `*_name` | `core/database/base.py`, `production/database/model.py` |
| F3 | Serviços de produção e de inventário recebem `SecurityContext` e não lêem o token. Leituras usam `company_id` e `role` | `production/services/*.py`, `inventory/services/ledger.py` |
| F4 | `verify_user_password` já valida senha, usuário ativo, vínculo ativo, empresa ativa e ausência de senha provisória | `auth/credentials.py` |
| F5 | `device_id` existe e está vazio em `stock_movements` e na auditoria de inventário (`VARCHAR(100)`) | `inventory/database/model.py` |
| F6 | O frontend só envia `Authorization: Bearer <JWT>` e as guardas de rota exigem sessão de usuário | `shared/api/client.ts`, `features/auth/route.ts` |
| F7 | Não existe conceito de dispositivo. `device_info` guarda o User-Agent dos refresh tokens | `auth/database/model.py` |
| F8 | O cozinheiro já abre, conclui e cancela OPs; o que muda é a identificação de quem faz a ação | `production/services/*.py` |

---

## 2. Decisões

### Entidade e pareamento

| # | Decisão |
|---|---------|
| 1 | **Módulo `operational`.** Backend em `modules/operational/`, com `public.py`. Frontend em `features/operational/`. Nomes de módulo Python não aceitam hífen |
| 2 | **Dispositivo Operacional é entidade própria** (tabela `operational_devices`). Não é usuário, não tem linha em `users` nem papel, e nunca aparece como autor. Pode ser tablet, celular, computador ou monitor. Não há campo de tipo: o aparelho é identificado pelo nome |
| 3 | **Campos:** `id`, `company_id`, `name` (obrigatório, ex.: "bancada quente"), `status` (`active` ou `revoked`), `token_hash`, `paired_by`, `paired_at`, `revoked_by`, `revoked_at`, mais `created_by` e `created_at` pelo `AuditMixin` |
| 4 | **Pareamento:** o admin gera um código no painel. O código tem **6 caracteres**, vale **10 minutos**, é de **uso único** e é guardado só como hash. Após **5 tentativas erradas**, o código é invalidado e o admin gera outro |
| 5 | **Token do dispositivo:** emitido na troca do código. **Sem expiração automática.** Guardado só como hash. Só é trocado na revogação ou na regeneração feita pelo admin |
| 6 | **Revogação é imediata:** o dispositivo revogado perde leitura e ação na próxima requisição. Ações já gravadas não são desfeitas |
| 7 | **Vários dispositivos por empresa**, sem limite de quantidade no MVP |

### Permissões e identidade

| # | Decisão |
|---|---------|
| 8 | **Perfil do dispositivo = perfil de `cook`.** Acessa o que um cozinheiro acessa. Não acessa administração, equipe, configurações da empresa nem escrita de estoque manual |
| 9 | **Leitura não exige PIN.** Consultar OPs, fichas e a lista de cozinheiros para seleção usa só o token do dispositivo |
| 10 | **Ação protegida exige dupla condição:** token de dispositivo ativo **e** PIN de um cozinheiro ativo da mesma empresa, com papel `cook`. O dispositivo sozinho nunca executa ação protegida |
| 11 | **Ações protegidas (com PIN):** conforme a decisão 43 |
| 12 | **Sem sessão de funcionário.** Nenhuma identidade permanece selecionada depois da ação. O PIN é exigido só nas ações da decisão 43 |
| 13 | **Abertura em lote não pede PIN.** Cada preparo vira uma OP. O responsável provisório é o selecionado na abertura (decisão 47) |
| 14 | **Autenticação na própria requisição.** O PIN vai junto com a ação e é verificado na mesma transação da gravação. Não existe token intermediário de autorização |
| 15 | **Autor:** o cozinheiro cujo PIN foi validado. O `user_id` entra no contexto de ação, e as chaves estrangeiras de autoria continuam apontando só para `users.id` |

### PIN

| # | Decisão |
|---|---------|
| 16 | **PIN de 4 dígitos numéricos**, guardado como hash com o mesmo algoritmo do hash de senha do `auth`. Nunca em texto puro, na resposta da API ou em logs |
| 17 | **Não é único** na empresa. Cada cozinheiro tem o seu segredo. A identidade vem da seleção do nome seguida do PIN |
| 18 | **Só cozinheiros cadastram e usam PIN.** Admin e estoquista não têm PIN |
| 19 | **Cadastro e troca em "Meu PIN"**, na conta pessoal, só para papel `cook`. A tela não existe no dispositivo |
| 20 | **Troca exige a senha da conta** (reaproveita `verify_user_password`). O PIN atual não é pedido, porque o esquecimento usa o mesmo caminho |
| 21 | **PIN nunca é recuperado, só substituído.** Se a senha for esquecida, o admin gera senha provisória e o PIN atual permanece |
| 22 | **Cozinheiro sem PIN não aparece** como opção de operação. O dispositivo orienta a definir o PIN na conta pessoal |
| 23 | **Validade na hora da ação:** a checagem consulta o banco e confere membro ativo, papel `cook` e empresa ativa. Desativação e troca de papel têm efeito imediato |

### Bloqueio e limites

| # | Decisão |
|---|---------|
| 24 | **Bloqueio por cozinheiro:** 5 erros seguidos bloqueiam o PIN daquele cozinheiro por **5 minutos**. O acerto zera a contagem. Trocar o PIN com a senha da conta remove o bloqueio |
| 25 | **Bloqueio por dispositivo:** **20 erros em 10 minutos** bloqueiam as ações do aparelho por **10 minutos**. A leitura continua liberada |
| 26 | **Aviso ao admin:** cada bloqueio de dispositivo gera registro no histórico e aviso no painel |
| 27 | **Contadores persistidos no banco**, para valer entre instâncias e reinícios |

### Autoria, integridade e histórico

| # | Decisão |
|---|---------|
| 28 | **Serviços de produção e inventário não mudam de lógica.** Só a origem do contexto muda: a dependência nova monta o `SecurityContext` do cozinheiro validado |
| 29 | **Serviços de leitura tipam um contrato mínimo** (`company_id` e `role`), e não `SecurityContext`. Assim o dispositivo lê sem usuário, e o `SecurityContext` do `auth` não muda |
| 30 | **`device_id` é preenchido** em `stock_movements` e `inventory_audit_logs` com o id do dispositivo que executou a ação. Revoga a decisão 15 do `transactions` (Lote 2C) |
| 31 | **Auditoria própria** em `operational_device_events` (append-only): pareamento, revogação, PIN incorreto, bloqueios, troca de PIN e ação protegida (cozinheiro, dispositivo, tipo de ação, id da OP ou do pedido) |
| 32 | **A conclusão usa a trava da OP pendente** (`_lock_pending`). Uma OP encerrada em um dispositivo não pode ser encerrada por outro |

### Frontend e telas

| # | Decisão |
|---|---------|
| 34 | **Modo do dispositivo** é uma área própria, com guarda de rota separada da sessão de usuário. A sessão de cozinheiro nunca é aberta no dispositivo |
| 35 | **Telas do modo do dispositivo:** visão geral de produção, nova produção (abertura sem PIN, com responsável provisório), detalhe da OP, concluir, cancelar, registrar perda, descarte de lote, perda de vencidos, fichas em leitura, e separação e devolução como hoje. Nenhuma tela de administração |
| 36 | **Seleção de cozinheiro + teclado de PIN** é um componente compartilhado, usado em todas as ações com PIN |
| 37 | **Responsivo**, sem exigência de tipo de aparelho |
| 38 | **Cliente HTTP do dispositivo** envia o token em cabeçalho próprio e não usa o JWT da sessão |
| 39 | _Substituída pelas decisões 42 e 43._ |
| 40 | **Responsável da OP.** Quem encerra (conclui, cancela ou declara perda) é o responsável final. A escolha na abertura é provisória, para agilizar. Ver decisão 47 |
| 41 | **Sem indicação de cozinheiro no cabeçalho do dispositivo.** Nenhuma tag ou chip mostra identidade logada. A identidade aparece só na coluna de autoria, depois da ação |
| 42 | **Separação e devolução não pedem PIN.** Mantêm o método atual, sem lote e sem lista pendente. Cada leitura de QR grava na hora, e o desfazer devolve. O registro de quem separou é o dispositivo (decisão 30) |
| 43 | **Ações com PIN:** concluir OP, **todo tipo de cancelamento** (por insumo não usado e por perda), registrar perda, descarte de lote e perda de vencidos. Para perda, o cozinheiro seleciona o nome e confirma o PIN. Abertura, separação, devolução, leitura, consulta, navegação e reimpressão de etiquetas não pedem PIN |
| 44 | **Ordem LIFO na seleção, por dispositivo.** O cozinheiro selecionado por último aparece primeiro. Quem nunca foi selecionado no aparelho vem depois, em ordem alfabética. A ordem é guardada no servidor, em uma linha por dispositivo e cozinheiro, e não se reordena com a tela aberta. "Selecionado" significa escolhido como responsável na abertura ou no encerramento |
| 45 | **Diálogo em etapas, sem modais empilhados.** A identificação é a segunda etapa do próprio diálogo da ação. A seleção mostra uma faixa com os três primeiros da ordem LIFO e um botão "Outros" para a grade completa, dentro do mesmo diálogo. Ao voltar, os dados do formulário são preservados. O foco vai para o primeiro campo da nova etapa, e a mudança é anunciada a leitores de tela |
| 46 | **Separação mantém o método atual.** Nenhuma mudança de fluxo, tela ou backend além da ausência de PIN (decisão 42). A separação por insumo sem lote, com distribuição automática pela validade, foi descartada |
| 47 | **Responsável com histórico.** Na abertura, o cozinheiro seleciona o responsável provisório, sem PIN. Na conclusão, cancelamento ou perda, quem confirma com PIN é o responsável final, pré-selecionado com o provisório, que pode ser trocado na hora. Cada troca gera evento no histórico, com data e horário. Nada é sobrescrito |
| 48 | **Campos de autoria da OP:** "Aberta por (declarado)" (quem foi selecionado na abertura, sem autenticação), "Encerrada por (autenticado)" (quem confirmou com PIN) e "Responsável atual" (o final, após o encerramento). Histórico de responsáveis em tabela própria, append-only |
| 49 | **Divergência em relação ao documento de origem, registrada e confirmada pelo usuário em 2026-11-12.** O documento exige PIN em toda operação protegida, inclusive na abertura e na separação (seções 2.2, 2.3 e 3.3). Este acordo remove o PIN da abertura, da separação e da devolução, e mantém o PIN nas ações de encerramento, cancelamento e perda, pelo fluxo da cozinha |

### Decisões substituídas

| Número | Substituída por | Motivo |
|--------|-----------------|--------|
| 33 | 48 | Autoria da OP passou a ter três campos |
| 39 | 42 e 43 | Separação e devolução saíram das ações com PIN |

---

## 3. Consequências

| Área | Consequência |
|------|--------------|
| `auth` | Sem mudança em `SecurityContext`, `get_security_context`, `verify_user_password` ou membros |
| `production` | Rotas de ação recebem a dependência nova. Abertura não recebe PIN. Conclusão, cancelamento e perda recebem o responsável final. Histórico de responsáveis em tabela própria |
| `inventory` | `device_id` no livro-razão e na auditoria. Leituras trocam a tipagem para o contrato mínimo. Separação e devolução não mudam de fluxo |
| `recipes` | Leitura trocada para o contrato mínimo |
| `transactions` | Revoga a decisão 15 do Lote 2C |
| Banco | `operational_devices`, `operational_pairing_codes`, `operational_device_events`, contadores de bloqueio, histórico de responsáveis da OP e colunas de dispositivo na OP. Uma migração por spec |
| Frontend | Área do dispositivo com guarda própria, cliente com cabeçalho de dispositivo, "Meu PIN" na conta pessoal e o componente de identificação com etapas |
| Testes | Dupla exigência, PIN incorreto, bloqueio por cozinheiro e por dispositivo, desativação e troca de papel com efeito imediato, revogação, pareamento expirado e reutilizado, conclusão concorrente, troca de responsável com histórico |

---

## 4. Endpoints (rascunho para as specs de backend)

Prefixo `/api/operational`. Formatos finais nas specs, seguindo `rules/api-contract.md`.

| Método | Rota | Quem chama | Função |
|--------|------|------------|--------|
| POST | `/devices/pairing-codes` | admin (sessão) | Gera código de pareamento |
| POST | `/devices/pair` | dispositivo (código) | Troca código por token |
| GET | `/devices` | admin (sessão) | Lista dispositivos |
| POST | `/devices/{id}/revoke` | admin (sessão) | Revoga dispositivo |
| POST | `/devices/{id}/regenerate` | admin (sessão) | Gera novo token |
| GET | `/operators` | dispositivo | Lista cozinheiros ativos com PIN cadastrado (nome e id), na ordem LIFO |
| PUT | `/me/pin` | cozinheiro (sessão + senha) | Cadastra ou troca o PIN |
| POST | `/operators/{id}/verify-pin` | dispositivo | Confere PIN para a tela, sem efeito e sem contar como ação |
| — | rotas de conclusão, cancelamento, perda, descarte e perda de vencidos | dispositivo + cozinheiro + PIN | Recebem `operator_id` e `pin` no corpo |
| — | rota de abertura de pedido | dispositivo + responsável provisório | Recebe `responsible_id`, sem PIN |

Erros novos (códigos em inglês, mensagens em PT-BR): `INVALID_PAIRING_CODE`, `PAIRING_CODE_EXPIRED`, `DEVICE_REVOKED`, `DEVICE_BLOCKED`, `OPERATOR_BLOCKED`, `INVALID_PIN`, `OPERATOR_NOT_ALLOWED`, `PIN_NOT_SET`.

---

## 5. Specs

Uma branch para a série (`feat/operational-device`), um commit por spec concluída e um único PR para `develop` no fim. Devolução com tela própria e design para celular ficam fora desta série.

| Spec | Escopo | Camada | Depende de |
|------|--------|--------|------------|
| Operational 01 | Entidade `operational_devices`, pareamento, token, revogação, auditoria de pareamento | Backend | — |
| Operational 02 | PIN: hash, `PUT /me/pin`, verificação, bloqueios por cozinheiro e por dispositivo, contadores, aviso ao admin | Backend | 01 |
| Operational 03 | Dependência de ação (dispositivo + PIN), contrato mínimo de leitura em `production`, `inventory` e `recipes`, `device_id` em movimentações e auditoria | Backend | 01, 02 |
| Operational 04 | Autoria da OP: campos declarado, autenticado e responsável atual, histórico de responsáveis, colunas de dispositivo na OP | Backend | 03 |
| Operational 05 | Ações protegidas em `production` e `inventory`: concluir, cancelar (todos os tipos), perda, descarte de lote e perda de vencidos, com responsável final e histórico | Backend | 04 |
| Operational 06 | Administração de dispositivos: lista, código de pareamento, revogação, alertas de bloqueio | Frontend | 01, 02 |
| Operational 07 | "Meu PIN" na conta pessoal | Frontend | 02 |
| Operational 08 | Modo do dispositivo no navegador: guarda, cliente com token, seleção LIFO, diálogo em etapas, menus das tabelas, estados de PIN | Frontend | 03, 05 |

Ordem: 01 → 02 → 03 → 04 → 05. As specs 06 e 07 podem sair em paralelo depois de 02. A 08 começa depois de 05.

---

## 6. Pontos pendentes

| # | Ponto | Situação | Spec |
|---|-------|----------|------|
| P1 | Autenticação na própria requisição (decisão 14) | Confirmado | 03 |
| P2 | Números de bloqueio e de pareamento (decisões 4, 24 e 25) | Confirmado | 01, 02 |
| P3 | `name` obrigatório no dispositivo (decisão 3) | Aceito | 01 |
| P4 | Armazenamento do token no navegador do dispositivo | Aberto: revisar com a equipe antes da spec | 08 |
| P5 | Gravar `device_id` de abertura e de encerramento na OP | Aceito, em colunas nulas | 04 |
| P6 | Leitura de estoque no dispositivo: seguir o que `cook` já tem | Aceito | 08 |
| P7 | Aviso ao admin só no painel no MVP | Aceito | 02 |
| P8 | Recuperação de senha por e-mail segue pós-MVP. Esquecimento depende do reset do admin | Aceito | 07 |
| P9 | Tela própria para devolução em lote | Adiada | — |
| P10 | Design para celular da conta pessoal e do modo do dispositivo | Adiado | — |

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

---

## 8. Previews

[`previews/`](./previews/README.md) reúne as telas de referência: produções no app e no dispositivo, pareamento e Meu PIN, descarte e perda de vencidos, e responsável, PIN e histórico, incluindo os estados de PIN incorreto, cozinheiro bloqueado e dispositivo bloqueado. Os previews são referência visual e de fluxo. A implementação segue a organização do sistema.
