# Especificação Técnica — Módulo de Equipe (`team`)

> **Estado (2026-10-01) — atualização pedida pelo usuário:** este documento é o plano original do time (RFC). Depois dele, a [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) trocou o modelo multiempresa por **um funcionário em uma única empresa**, e a série foi implementada (Auth 13–15, Team 01–05, UI-04; [`SUMMARY.md`](../SUMMARY.md)). O texto abaixo foi mantido como registro do plano; **onde ele diverge do que está implementado, valem as specs concluídas** (`specs/team/completed/`, `specs/auth/completed/`). As seções marcadas com "Substituída pela ADR-001" descrevem um comportamento que não existe.
>
> | Seção do plano | O que vale hoje |
> |----------------|-----------------|
> | §1, §32 (itens 2 e 4), §34 | Não há vínculo de usuário existente nem usuário em várias empresas: o cadastro **sempre cria um usuário novo** com senha provisória (`UNIQUE(user_id)` em `company_members`). |
> | §4.1, §4.2 | `must_change_password`, `temporary_password_expires_at`, `temporary_password_issued_at` e `temporary_password_issued_by` ficam em `users` (Auth 13 / Spec 13). |
> | §5.1, §12, §25 | `POST /api/v1/team/members/check-email` com o e-mail **no corpo** (nunca na URL); responde só `status`: `available`, `already_member` ou `email_in_use`, sem nenhum dado do dono do e-mail (Team 02). |
> | §6, §7, §9, §13, §28 | `POST /api/v1/team/members` cria o pendente e devolve `member` + `temporary_password` uma única vez; e-mail da própria equipe → `409 MEMBER_ALREADY_EXISTS`, de outro restaurante → `409 EMAIL_ALREADY_REGISTERED` (Team 02). |
> | §8, §18, §19, §29, §32 (item 18) | Sem seleção de empresa: o login responde `next_step = session` ou `change_password` (Auth 14). |
> | §10, §20, §26 | Quem tem senha provisória recebe só um token de etapa no login; a sessão começa depois de `POST /api/v1/auth/change-password` (`challenge_token`, `new_password`, `accept_terms`), na tela "Crie sua senha" (Auth 14 e 15). Uma senha provisória vencida responde `TEMPORARY_PASSWORD_EXPIRED`. |
> | §14 | Filtros `role`, `status` (`active`, `pending`, `inactive`) e `search`; ativos primeiro (Team 01). |
> | §15, §16, §21 | Além de cargo e status: `PATCH …/{member_id}` (nome e telefone), `POST …/{member_id}/temporary-password` (nova senha provisória) e `DELETE …/{member_id}` (só pendente). O admin não altera o próprio acesso (`403 CANNOT_MODIFY_SELF`) e o último admin ativo é protegido com `SELECT … FOR UPDATE` (Team 03). |
> | §23 | Desativar e gerar nova senha revogam os refresh tokens, e o próximo refresh responde `401 SESSION_INVALID` sem alarme de roubo (Spec 06, revisões 4 e 5). O access token já emitido vale até expirar (até 15 minutos): limitação aceita no acordo, decisão 3. |
> | Telas | `/configuracoes/equipe` (lista e ações) e `/configuracoes/equipe/novo` (cadastro), só para admin (Team 04 e 05). |
>
> As decisões e o porquê de cada uma estão no [acordo do `team`](../claude/MEMORY.md); os riscos ainda abertos, em [`PREOCUPACOES-OPERACIONAIS.md`](../PREOCUPACOES-OPERACIONAIS.md).

## 1. Visão Geral

O módulo `team` é responsável pelo gerenciamento dos colaboradores vinculados a uma empresa/restaurante.

A responsabilidade do módulo inclui:

* Cadastro de novos colaboradores.
* Vinculação de usuários existentes a uma empresa.
* Consulta e validação de e-mails.
* Gerenciamento de cargos.
* Ativação e desativação de colaboradores.
* Aplicação das regras de proteção contra remoção do último administrador.
* Geração e gerenciamento de senhas provisórias.
* Garantia do isolamento entre diferentes empresas.
* Integração com os mecanismos de autenticação existentes.

O módulo deve manter uma separação clara entre:

* **Autenticação e ciclo de vida das credenciais**, responsabilidade do módulo `auth`.
* **Gestão de colaboradores e vínculos com empresas**, responsabilidade do módulo `team`.

---

# 2. Arquitetura e Fronteiras do Módulo

## 2.1 Localização

O módulo será localizado em:

```text
backend/src/modules/team/
```

## 2.2 Regra Arquitetural

O módulo `team` não deve acessar diretamente arquivos ou implementações internas do módulo `auth`.

Qualquer dependência compartilhada entre os módulos deve ser consumida exclusivamente através do contrato público disponibilizado por `auth`.

O módulo `team` pode consumir:

* Contextos de autenticação.
* Dependências de autorização.
* Enumeração de cargos.
* Funções públicas relacionadas ao gerenciamento de credenciais.

A implementação interna do módulo `auth` permanece encapsulada.

## 2.3 Contratos Consumidos do Módulo de Autenticação

O módulo `team` utiliza os seguintes contratos públicos:

### Contextos de segurança

* `AdminContext`
* `CurrentContext`

### Autorização

* `require_roles`

### Cargos

* `CompanyRole`

Cargos suportados:

```text
admin
stockist
cook
```

### Credenciais

* `hash_password`

---

# 3. Estrutura do Módulo

A estrutura inicial do módulo deverá ser:

```text
backend/src/modules/team/
├── __init__.py
├── router.py
├── service.py
├── schema.py
├── errors.py
└── database/
    ├── __init__.py
    └── repository.py
```

## 3.1 `router.py`

Responsável exclusivamente pela camada HTTP do módulo.

Deve conter:

* Definição das rotas.
* Dependências de autenticação/autorização.
* Recebimento dos schemas.
* Delegação das operações para o `service`.
* Conversão dos resultados para os schemas de resposta.

As rotas serão montadas sob:

```text
/api/v1/team
```

## 3.2 `service.py`

Responsável pelas regras de negócio do módulo.

Deve concentrar:

* Cadastro de colaboradores.
* Verificação de existência de usuários.
* Criação de usuários.
* Geração de senhas provisórias.
* Criação de vínculos com empresas.
* Alteração de cargos.
* Ativação e desativação de membros.
* Validação da regra do último administrador.
* Orquestração das operações envolvendo usuários e membros.

## 3.3 `schema.py`

Responsável pelos schemas Pydantic utilizados na entrada e saída das APIs.

Deve conter os modelos necessários para:

* Cadastro.
* Verificação de e-mail.
* Alteração de cargo.
* Alteração de status.
* Listagem.
* Paginação.
* Respostas de criação e atualização.

## 3.4 `errors.py`

Responsável pelos erros específicos do domínio do módulo.

Entre os códigos esperados estão:

```text
MEMBER_ALREADY_EXISTS
LAST_ADMIN_CANNOT_BE_REMOVED
```

Novos códigos de erro específicos do domínio devem ser adicionados neste módulo quando necessário.

## 3.5 `database/repository.py`

Responsável exclusivamente pelo acesso aos dados relacionados ao módulo.

Deve concentrar:

* Consultas em `users`.
* Consultas em `company_members`.
* Criação de usuários.
* Criação de vínculos.
* Atualização de vínculos.
* Consultas paginadas.
* Consultas de existência.
* Operações relacionadas à invalidação de sessões quando necessário.

O repository não deve conter regras de negócio complexas.

---

# 4. Modelo Conceitual

O módulo trabalha principalmente com três entidades:

```text
users
company_members
refresh_tokens
```

## 4.1 `users`

Representa a identidade global de um usuário no sistema.

Um usuário pode existir independentemente de uma empresa específica.

Entre os dados relevantes estão:

* `id`
* `email`
* `name`
* `password_hash`
* `must_change_password`

O e-mail identifica globalmente o usuário.

## 4.2 `company_members`

Representa o vínculo entre um usuário e uma empresa.

Um mesmo usuário pode possuir múltiplos vínculos:

```text
User
 ├── Company A
 ├── Company B
 └── Company C
```

O vínculo possui, entre outros:

* `id`
* `user_id`
* `company_id`
* `role`
* `is_active`
* `joined_at`

O cargo pertence ao vínculo com a empresa, e não ao usuário globalmente.

Portanto, o mesmo usuário pode exercer cargos diferentes em empresas diferentes.

Exemplo:

```text
Usuário João

Empresa A → admin
Empresa B → stockist
Empresa C → cook
```

## 4.3 `refresh_tokens`

Os tokens de refresh são utilizados para controlar a persistência das sessões.

Quando um colaborador é desativado ou perde determinadas permissões, suas sessões relacionadas à empresa devem ser invalidadas imediatamente.

---

# 5. Fluxos de Negócio

## 5.1 Verificação Prévia de E-mail em Tempo Real

O frontend deve executar chamadas assíncronas para verificar o e-mail informado no formulário de cadastro.

A chamada deve utilizar debounce para evitar requisições excessivas enquanto o administrador digita.

O backend deve avaliar:

1. Se o e-mail existe globalmente na tabela `users`.
2. Se o usuário possui vínculo com a empresa ativa.
3. Se o vínculo existente está ativo ou inativo.

O endpoint deve ser protegido por autenticação e autorização administrativa.

A verificação não deve ser acessível publicamente.

---

# 6. Cadastro de Membro

O cadastro possui três cenários principais.

## 6.1 Cenário 1 — E-mail já cadastrado na mesma empresa

### Condição

O e-mail informado corresponde a um usuário existente na tabela `users` e existe um registro correspondente em `company_members` para o `company_id` atual.

O vínculo pode estar:

```text
is_active = true
```

ou:

```text
is_active = false
```

### Comportamento

O sistema deve rejeitar o novo cadastro.

Nenhum novo vínculo deve ser criado.

A API deve retornar:

```http
409 Conflict
```

com o código:

```text
MEMBER_ALREADY_EXISTS
```

Isso impede a existência de vínculos duplicados entre o mesmo usuário e a mesma empresa.

### Feedback no frontend

O formulário deve informar imediatamente que o usuário já possui vínculo com aquela empresa.

O botão de envio deve permanecer bloqueado enquanto o estado for considerado inválido.

---

# 7. Cenário 2 — Usuário Existente em Outra Empresa

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** um e-mail de outro restaurante não é vinculado; o cadastro responde `409 EMAIL_ALREADY_REGISTERED`. Veja o estado no topo deste documento.

## 7.1 Condição

O e-mail informado existe na tabela global `users`, porém o usuário não possui vínculo com a empresa atualmente selecionada.

Exemplo:

```text
users
└── user@example.com

company_members
├── user → Empresa A
└── sem vínculo → Empresa B
```

## 7.2 Comportamento

O sistema deve criar somente um novo registro em:

```text
company_members
```

associando:

```text
user_id
company_id
role
```

Não deve ser criado um novo registro em `users`.

## 7.3 Senha

Nenhuma senha provisória deve ser gerada.

O usuário já possui credenciais globais.

A resposta deverá indicar:

```json
{
  "is_new_user": false,
  "temporary_password": null
}
```

---

# 8. Seleção de Empresa no Login

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** cada funcionário tem uma única empresa, e o login não tem seleção de empresa. Veja o estado no topo deste documento.

Quando um usuário possuir mais de um vínculo ativo:

```text
company_members.is_active = true
```

o login não deve estabelecer imediatamente uma sessão definitiva para uma empresa específica.

O fluxo deverá ser:

```text
Login
  ↓
Validação das credenciais
  ↓
Consulta dos vínculos ativos
  ↓
Mais de uma empresa?
  ↓
SIM
  ↓
REQUIRES_COMPANY_SELECTION
  ↓
Usuário seleciona empresa
  ↓
Sessão definitiva
```

O usuário deverá selecionar explicitamente a empresa na qual deseja entrar.

---

# 9. Cenário 3 — E-mail Inédito no Sistema

## 9.1 Condição

O e-mail informado não existe na tabela:

```text
users
```

## 9.2 Criação do Usuário

O sistema deverá:

1. Gerar uma senha temporária aleatória.
2. Gerar o hash da senha.
3. Criar o usuário.
4. Definir `must_change_password = true`.
5. Criar o vínculo com a empresa.
6. Definir `is_active = true`.
7. Retornar a senha provisória somente uma vez ao administrador.

A senha nunca deve ser persistida em texto puro.

## 9.3 Senha

A senha temporária deve possuir alta entropia e ser gerada exclusivamente utilizando mecanismos criptograficamente seguros.

Exemplos aceitáveis:

```python
secrets.token_urlsafe(...)
```

ou uma geração equivalente baseada no módulo `secrets`.

O hash persistido deve utilizar Argon2id.

---

# 10. Primeiro Acesso

Um usuário criado através do fluxo de novo cadastro terá:

```text
must_change_password = true
```

Durante o primeiro acesso, o sistema deverá impedir o acesso às funcionalidades operacionais até que o usuário defina uma senha definitiva.

O fluxo será:

```text
Login
  ↓
Credenciais válidas
  ↓
must_change_password = true
  ↓
Bloqueio das funcionalidades operacionais
  ↓
Tela de alteração de senha
  ↓
Nova senha definida
  ↓
must_change_password = false
  ↓
Acesso normal
```

---

# 11. Endpoints da API

Todas as rotas do módulo utilizam o prefixo:

```text
/api/v1/team
```

Todas as operações administrativas exigem autenticação através de `AdminContext`.

---

# 12. GET `/api/v1/team/members/check-email`

## Objetivo

Verificar a disponibilidade de um e-mail durante o preenchimento do formulário de cadastro.

## Query Parameters

```text
email
```

O e-mail deve ser normalizado antes da consulta.

## Resposta — E-mail disponível

```http
200 OK
```

```json
{
  "status": "available",
  "existing_name": null
}
```

## Resposta — Usuário já pertence à empresa

```json
{
  "status": "exists_same_company",
  "existing_name": "Helena Martins"
}
```

## Resposta — Usuário pertence a outra empresa

```json
{
  "status": "exists_other_company",
  "existing_name": "Helena Martins"
}
```

Os valores possíveis de `status` são:

```text
available
exists_same_company
exists_other_company
```

---

# 13. POST `/api/v1/team/members`

## Objetivo

Cadastrar um novo colaborador ou associar um usuário existente à empresa atual.

## Request Body

```json
{
  "email": "colaborador@email.com",
  "name": "Nome Completo",
  "role": "stockist"
}
```

## Usuário Novo

Resposta:

```http
201 Created
```

```json
{
  "member_id": "uuid",
  "user_id": "uuid",
  "email": "colaborador@email.com",
  "role": "stockist",
  "is_new_user": true,
  "temporary_password": "SenhaProvisoriaGerada123!"
}
```

A senha temporária deve ser exibida apenas nesta resposta e não deve ser armazenada em texto puro.

## Usuário Existente

Resposta:

```http
201 Created
```

```json
{
  "member_id": "uuid",
  "user_id": "uuid",
  "email": "colaborador@email.com",
  "role": "stockist",
  "is_new_user": false,
  "temporary_password": null
}
```

## Vínculo Já Existente

Resposta:

```http
409 Conflict
```

Código:

```text
MEMBER_ALREADY_EXISTS
```

---

# 14. GET `/api/v1/team/members`

## Objetivo

Listar os colaboradores vinculados à empresa atual.

## Query Parameters

```text
page
page_size
role
is_active
search
```

### `page`

Página atual.

### `page_size`

Quantidade de registros por página.

### `role`

Filtro opcional por cargo:

```text
admin
stockist
cook
```

### `is_active`

Filtro opcional:

```text
true
false
```

### `search`

Busca opcional por:

* nome;
* e-mail.

## Resposta

A API deve retornar um envelope paginado contendo:

* `id`
* `user_id`
* `name`
* `email`
* `role`
* `is_active`
* `joined_at`

A paginação deve permitir que o frontend conheça:

* registros da página atual;
* quantidade total;
* página atual;
* tamanho da página;
* quantidade de páginas, quando aplicável.

---

# 15. PATCH `/api/v1/team/members/{member_id}/role`

## Objetivo

Alterar o cargo de um colaborador dentro da empresa atual.

## Request Body

```json
{
  "role": "admin"
}
```

Cargos permitidos:

```text
admin
stockist
cook
```

## Resposta de sucesso

```http
200 OK
```

Retorna o membro atualizado.

## Membro não encontrado

```http
404 Not Found
```

O sistema deve retornar `404` quando o membro:

* não existir;
* não pertencer à empresa ativa;
* ou não puder ser localizado dentro do tenant atual.

Essa estratégia evita vazamento da existência de recursos pertencentes a outros tenants.

## Violação do último administrador

```http
409 Conflict
```

Código:

```text
LAST_ADMIN_CANNOT_BE_REMOVED
```

---

# 16. PATCH `/api/v1/team/members/{member_id}/status`

## Objetivo

Ativar ou desativar o acesso de um colaborador na empresa atual.

## Request Body

```json
{
  "is_active": false
}
```

## Resposta de sucesso

```http
200 OK
```

Retorna o membro atualizado.

## Membro não encontrado

```http
404 Not Found
```

O sistema deve tratar membros pertencentes a outros tenants como inexistentes para aquela operação.

## Violação do último administrador

```http
409 Conflict
```

Código:

```text
LAST_ADMIN_CANNOT_BE_REMOVED
```

---

# 17. Ajustes Necessários no Módulo de Autenticação

O módulo `auth` deverá fornecer suporte aos fluxos necessários para o gerenciamento de múltiplas empresas e alteração obrigatória de senha.

Essas alterações devem respeitar a separação de responsabilidades entre `auth` e `team`.

---

# 18. Login com Múltiplas Empresas

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** o login responde `next_step = session` ou `change_password`. Veja o estado no topo deste documento.

## POST `/api/v1/auth/login`

Durante o login, depois que as credenciais forem validadas, o sistema deve consultar os vínculos ativos do usuário.

### Um vínculo ativo

Caso exista somente uma empresa ativa:

```text
company_members.is_active = true
```

o login poderá continuar normalmente.

### Múltiplos vínculos ativos

Caso existam duas ou mais empresas ativas, o sistema deverá retornar:

```text
REQUIRES_COMPANY_SELECTION
```

juntamente com:

* um token temporário para a etapa de seleção;
* a lista de empresas disponíveis.

O token temporário não deve representar uma sessão definitiva em uma empresa.

---

# 19. Seleção de Empresa

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** não existe `/api/v1/auth/select-company`. Veja o estado no topo deste documento.

## POST `/api/v1/auth/select-company`

Recebe o identificador da empresa escolhida pelo usuário.

O backend deverá validar:

1. A validade do token temporário.
2. A identidade do usuário.
3. A existência do vínculo.
4. O `company_id`.
5. Se o vínculo está ativo.

Depois da validação, deverá emitir a sessão definitiva.

A sessão definitiva deverá conter:

```text
access_token
refresh_token
```

O `refresh_token` deve ser enviado utilizando o mecanismo seguro definido pelo módulo de autenticação, incluindo cookie `HttpOnly` quando aplicável.

---

# 20. Alteração Obrigatória de Senha

## POST `/api/v1/auth/change-password`

Essa rota será responsável por permitir que usuários com:

```text
must_change_password = true
```

definam sua senha definitiva.

Após a alteração:

```text
must_change_password = false
```

As sessões antigas devem ser revogadas conforme as regras de segurança do sistema.

A nova senha deve ser armazenada somente em formato de hash seguro.

A senha anterior e a senha temporária nunca devem ser registradas em logs.

---

# 21. Regra de Proteção do Último Administrador

O sistema deve impedir que uma empresa fique sem nenhum administrador ativo.

A condição relevante é:

```text
company_members.role = 'admin'
AND
company_members.is_active = true
```

Antes de:

* desativar um administrador;
* alterar o cargo de um administrador;

o backend deverá verificar se o membro selecionado é o único administrador ativo da empresa.

Caso seja:

```http
409 Conflict
```

Código:

```text
LAST_ADMIN_CANNOT_BE_REMOVED
```

Nenhuma alteração deverá ser persistida.

---

# 22. Isolamento Estrito de Tenant

Todas as operações do módulo devem respeitar obrigatoriamente o contexto da empresa atual.

Consultas e mutações relacionadas a `company_members` devem utilizar:

```text
company_id = ctx.company_id
```

como restrição obrigatória.

Exemplo conceitual:

```sql
WHERE
    id = :member_id
    AND company_id = :company_id
```

Nunca deve ser possível obter, alterar ou remover um membro pertencente a outra empresa apenas conhecendo seu `member_id`.

Quando um `member_id` não pertencer à empresa atual, a resposta deve ser:

```http
404 Not Found
```

e não:

```http
403 Forbidden
```

quando a intenção for impedir o vazamento da existência do recurso.

---

# 23. Invalidação Imediata de Sessões

Quando um colaborador for desativado:

```text
company_members.is_active = false
```

as sessões relacionadas ao vínculo devem ser invalidadas imediatamente.

Da mesma forma, quando uma alteração de cargo exigir invalidação da sessão atual, os tokens correspondentes deverão ser revogados.

A operação deverá atualizar:

```text
refresh_tokens.revoked_at = NOW()
```

para os registros correspondentes ao:

```text
user_id
company_id
```

O objetivo é impedir que um refresh posterior restaure uma sessão que já deveria estar invalidada.

Fluxo:

```text
Administrador desativa membro
        ↓
Atualiza company_members.is_active
        ↓
Localiza refresh_tokens do user_id + company_id
        ↓
Atualiza revoked_at
        ↓
Sessão não pode mais ser renovada
```

---

# 24. Ciclo de Vida da Senha Temporária

A senha provisória deve existir somente durante o fluxo de criação do usuário.

## Geração

A geração deve utilizar uma fonte criptograficamente segura.

Exemplo:

```python
secrets.token_urlsafe(...)
```

## Persistência

Nunca armazenar:

```text
temporary_password
```

em texto puro.

O banco deve armazenar somente:

```text
password_hash
```

utilizando Argon2id.

## Resposta

A senha temporária poderá aparecer somente na resposta do:

```http
POST /api/v1/team/members
```

quando um novo usuário for criado.

## Logs

A senha temporária não deve aparecer em:

* logs da aplicação;
* logs de auditoria;
* mensagens de erro;
* banco de dados;
* eventos;
* traces;
* métricas;
* arquivos temporários.

---

# 25. Proteção Contra Enumeração de Usuários

O endpoint:

```text
GET /api/v1/team/members/check-email
```

pode revelar indiretamente se um e-mail existe no sistema.

Por isso, deve ser protegido por:

* autenticação Bearer;
* `AdminContext`;
* autorização compatível com o papel administrativo.

Usuários externos ou não autorizados não devem conseguir utilizar o endpoint para realizar enumeração automatizada de contas.

---

# 26. Bloqueio de Operações Durante Troca Obrigatória de Senha

Enquanto:

```text
must_change_password = true
```

o usuário não deve conseguir acessar funcionalidades operacionais do sistema.

Exemplos:

* movimentações de estoque;
* pedidos;
* fichas técnicas;
* operações financeiras;
* demais recursos protegidos do sistema.

O bloqueio deve existir no backend.

O frontend também deverá refletir esse estado e direcionar o usuário para a alteração obrigatória de senha.

O frontend não deve ser considerado o mecanismo primário de segurança.

O backend deve continuar impedindo as operações mesmo que o cliente tente acessar diretamente os endpoints.

---

# 27. Fluxo Completo — Novo Colaborador

```text
Administrador abre cadastro
        ↓
Digita e-mail
        ↓
Frontend executa debounce
        ↓
GET /team/members/check-email
        ↓
E-mail não encontrado
        ↓
Administrador preenche nome + cargo
        ↓
POST /team/members
        ↓
Backend gera senha temporária
        ↓
Cria users
        ↓
password_hash = Argon2id
        ↓
must_change_password = true
        ↓
Cria company_members
        ↓
is_active = true
        ↓
Retorna senha temporária
        ↓
Administrador entrega a senha ao colaborador
        ↓
Colaborador realiza login
        ↓
Sistema detecta must_change_password
        ↓
Acesso operacional bloqueado
        ↓
Colaborador altera a senha
        ↓
must_change_password = false
        ↓
Acesso normal
```

---

# 28. Fluxo Completo — Usuário Existente em Outra Empresa

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** não há vínculo de usuário existente. Veja o estado no topo deste documento.

```text
Administrador abre cadastro
        ↓
Informa e-mail
        ↓
check-email
        ↓
Usuário existe
        ↓
Não possui vínculo com a empresa atual
        ↓
POST /team/members
        ↓
Não cria users
        ↓
Não gera senha
        ↓
Cria company_members
        ↓
Define role
        ↓
Define is_active = true
        ↓
Cadastro concluído
```

---

# 29. Fluxo Completo — Usuário com Múltiplas Empresas

> **Substituída pela [ADR-001](../adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md):** um usuário pertence a uma única empresa. Veja o estado no topo deste documento.

```text
Usuário informa e-mail + senha
        ↓
POST /auth/login
        ↓
Credenciais válidas
        ↓
Consulta vínculos ativos
        ↓
Mais de uma empresa?
        ↓
SIM
        ↓
REQUIRES_COMPANY_SELECTION
        ↓
Retorna token temporário
+ empresas disponíveis
        ↓
Usuário seleciona empresa
        ↓
POST /auth/select-company
        ↓
Validação do vínculo
        ↓
Emissão da sessão definitiva
        ↓
Access Token
+
Refresh Token
```

---

# 30. Fluxo Completo — Desativação de Colaborador

```text
Administrador solicita desativação
        ↓
Backend identifica company_id atual
        ↓
Busca member_id + company_id
        ↓
Membro encontrado?
        ↓
SIM
        ↓
É o último administrador ativo?
        ↓
SIM → 409 LAST_ADMIN_CANNOT_BE_REMOVED
        ↓
NÃO
        ↓
is_active = false
        ↓
Revoga refresh_tokens
        ↓
revoked_at = NOW()
        ↓
Retorna membro atualizado
```

---

# 31. Fluxo Completo — Alteração de Cargo

```text
Administrador solicita alteração
        ↓
Backend identifica company_id atual
        ↓
Busca member_id + company_id
        ↓
Membro encontrado?
        ↓
NÃO → 404
        ↓
SIM
        ↓
O membro é o único admin ativo?
        ↓
SIM + tentativa de remover admin
        ↓
409 LAST_ADMIN_CANNOT_BE_REMOVED
        ↓
Caso contrário
        ↓
Atualiza role
        ↓
Avalia necessidade de revogação da sessão
        ↓
Retorna membro atualizado
```

---

# 32. Regras de Integridade

As seguintes regras devem ser consideradas invariantes do módulo:

1. Um usuário não pode possuir dois vínculos para a mesma empresa.
2. Um usuário pode possuir vínculos com múltiplas empresas.
3. O cargo pertence ao vínculo `company_members`.
4. O cadastro de um usuário existente não deve gerar uma nova senha.
5. Um usuário novo deve possuir `must_change_password = true`.
6. Senhas nunca devem ser armazenadas em texto puro.
7. O hash das senhas deve utilizar Argon2id.
8. O último administrador ativo não pode ser removido ou rebaixado.
9. Operações de `team` devem respeitar o `company_id` do contexto.
10. Recursos pertencentes a outro tenant devem ser tratados como inexistentes.
11. Usuários desativados não devem conseguir renovar suas sessões relacionadas à empresa.
12. O endpoint de verificação de e-mail deve exigir autenticação administrativa.
13. O frontend não deve ser responsável sozinho por impor regras de segurança.
14. O backend deve validar todas as regras de autorização e integridade.
15. A senha temporária deve ser retornada somente no momento de sua criação.
16. A senha temporária nunca deve ser registrada em logs.
17. Usuários com `must_change_password = true` não devem acessar operações protegidas.
18. Usuários com múltiplas empresas ativas devem selecionar explicitamente a empresa antes da criação da sessão definitiva.

---

# 33. Princípios Arquiteturais

O módulo deve seguir os seguintes princípios:

## Encapsulamento

A implementação interna de `auth` não deve ser acessada diretamente pelo `team`.

## Separação de responsabilidades

`auth` é responsável por:

* identidade;
* autenticação;
* sessões;
* credenciais;
* refresh tokens.

`team` é responsável por:

* colaboradores;
* vínculos com empresas;
* cargos;
* status dos membros;
* regras específicas de gestão de equipe.

## Isolamento de Tenant

Toda operação relacionada a colaboradores deve ser limitada ao `company_id` presente no contexto autenticado.

## Segurança por padrão

As validações de segurança devem ocorrer no backend, independentemente do comportamento do frontend.

## Menor privilégio

Somente administradores devem executar operações administrativas do módulo.

## Não exposição de dados cross-tenant

A API não deve permitir que um usuário descubra a existência de recursos pertencentes a outra empresa.

---

# 34. Resultado Esperado

Ao final da implementação, o módulo `team` deverá fornecer uma camada independente e isolada para gerenciamento de colaboradores, permitindo:

* cadastrar novos usuários;
* reutilizar usuários existentes;
* associar usuários a múltiplas empresas;
* definir cargos por empresa;
* ativar e desativar colaboradores;
* impedir a remoção do último administrador;
* invalidar sessões imediatamente quando necessário;
* realizar verificação de e-mail durante o cadastro;
* exigir troca de senha no primeiro acesso;
* suportar seleção de empresa durante o login;
* manter isolamento estrito entre tenants;
* impedir enumeração não autorizada de usuários;
* manter senhas temporárias somente em memória durante o fluxo de criação;
* preservar a separação arquitetural entre autenticação e gerenciamento de equipe.

A implementação deve manter `auth` como autoridade sobre autenticação e credenciais, enquanto `team` atua como autoridade sobre os vínculos e o gerenciamento dos colaboradores dentro de cada empresa.
