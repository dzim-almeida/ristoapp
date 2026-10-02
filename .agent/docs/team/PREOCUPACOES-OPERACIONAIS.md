# Preocupações operacionais — acesso da equipe

| Campo | Valor |
|-------|-------|
| Status | Em discussão (2026-10-01) |
| Módulos | `team`, `auth` |
| Origem | Revisão da [ADR-001](./adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) com o usuário |
| Relacionado | [Acordo do `team`](./claude/MEMORY.md) |

Este documento registra os riscos de uso real que a ADR-001 e o fluxo de cadastro deixam em aberto, com as soluções possíveis para cada um. **Nada aqui está decidido.** Cada item termina com o que muda (ou não) nas specs já planejadas. Quando um item for decidido, ele vira uma decisão no acordo, uma ADR ou uma spec, e este documento aponta para lá.

---

## 1. Acesso rápido no chão de cozinha

### 1.1. O problema

O fluxo atual foi desenhado para o escritório: e-mail, senha forte, "lembrar de mim" e sessão por navegador. Na cozinha, a realidade é outra:

- **Aparelho compartilhado.** Um tablet ou terminal fixo na bancada ou no estoque, usado por várias pessoas no mesmo turno.
- **Mãos ocupadas, molhadas ou de luva.** Digitar e-mail e uma senha de 8+ caracteres num tablet engordurado leva tempo e gera erro.
- **Trocas frequentes.** O cozinheiro registra uma saída de estoque, sai, e o estoquista usa o mesmo aparelho logo depois.
- **Sessão esquecida aberta.** Se ninguém sai, a próxima pessoa age em nome da anterior, e a auditoria (`created_by`, Spec 08) registra o autor errado.
- **Login compartilhado** ("todo mundo usa a conta da cozinha") é o atalho natural quando entrar demora, e destrói a auditoria e o isolamento por cargo.

Hoje: access token de 15 min, refresh de 7 dias (30 com "lembrar de mim"), uma sessão por navegador (Spec 01, Spec 06). Não há troca rápida de usuário.

### 1.2. Soluções possíveis

| # | Solução | Como funciona | Prós | Contras |
|---|---------|---------------|------|---------|
| A | **Aparelho confiável + PIN** _(recomendada como direção)_ | O admin registra o tablet como "aparelho da cozinha" uma vez (login de admin, gera um token de aparelho de longa duração, guardado no aparelho). No dia a dia, a tela mostra a equipe da empresa; a pessoa toca no próprio nome e digita um **PIN de 4–6 dígitos**. A sessão é curta e só vale naquele aparelho. | Entrada em segundos; cada ação tem autor certo; o PIN sozinho não serve fora do aparelho registrado. | Novo conceito no `auth` (aparelho, PIN, sessão curta); exige limite de tentativas e bloqueio por PIN; o admin precisa gerir aparelhos. |
| B | **Troca rápida de usuário** | Variação da A sem registrar aparelho: a sessão do admin fica "por baixo" e os funcionários entram por cima com PIN. | Menos peças. | O PIN vira credencial de rede: precisa da mesma força de uma senha ou de limite rígido de tentativas. Mistura sessões. |
| C | **Crachá com QR ou NFC** | Cada funcionário tem um crachá; o tablet lê o código. Pode ser combinado com PIN (algo que tem + algo que sabe). | Muito rápido, funciona de luva. | Hardware e impressão; crachá perdido precisa ser revogado; leitor de NFC nem sempre existe no aparelho. |
| D | **Sessão longa por pessoa em aparelho pessoal** | Cada um usa o próprio celular com "lembrar de mim" de 30 dias. | Já existe hoje. | Não resolve aparelho compartilhado; celular na cozinha nem sempre é permitido (higiene). |
| E | **Conta compartilhada por cargo** | Uma conta "Cozinha" para todos. | Zero atrito. | **Descartada.** Perde a autoria das ações e contradiz o `AuditMixin`. |

Proteções que valem para A, B e C:

- **Bloqueio por inatividade** curto (ex.: 2–5 min sem toque volta à tela de seleção), configurável por empresa.
- **Saída explícita em um toque**, sempre visível.
- **Limite de tentativas de PIN** por pessoa e por aparelho, com bloqueio temporário e aviso ao admin.
- **PIN não é senha**: só funciona dentro de um aparelho registrado, nunca no login da web.
- O **cargo** continua valendo: a sessão por PIN tem o mesmo `role` do vínculo; o admin pode restringir o modo cozinha a `cook` e `stockist`.

### 1.3. Impacto nas specs planejadas

- **Nenhuma mudança obrigatória agora.** A solução A é um conjunto novo (aparelhos, PIN, sessão de aparelho) que cabe numa série própria depois do `team`.
- **Cuidado barato desde já (Spec 13 e Spec 14):** o token de etapa já usa `purpose`; manter o `SecurityContext` sem supor que toda sessão vem de e-mail e senha. Registrar no `refresh_tokens` a origem da sessão fica para quando a solução for escolhida.
- **Definir um PIN no primeiro acesso** pode entrar na tela de troca de senha (Spec 15) se a solução A for aprovada antes dela.

---

## 2. Funcionário sem e-mail próprio

### 2.1. O problema

O cadastro exige e-mail, e o e-mail é o login. Muitos cozinheiros, auxiliares e estoquistas não têm e-mail ou não usam. O admin acaba inventando um (`joao.cozinha@gmail.com`), que ninguém lê e que ocupa um e-mail único global para sempre.

### 2.2. Soluções possíveis

| # | Solução | Prós | Contras |
|---|---------|------|---------|
| A | **E-mail opcional + login por telefone** | Telefone é o que quase todo mundo tem; o cadastro já pede telefone. | Telefone vira identificador único (normalizado, `BRPhone`); troca de número é comum; muda o login e o `users`. |
| B | **E-mail opcional + nome de usuário por empresa** (ex.: `joao@trattoria`) | Não depende de nada externo; o admin escolhe. | Novo identificador; precisa de unicidade por empresa e de um formato de login diferente. |
| C | **Só PIN no aparelho** (ver §1, solução A) | Quem só trabalha na cozinha nunca digita login. | Não serve para acesso fora do aparelho registrado. |
| D | **Manter e-mail obrigatório** (hoje) | Nenhuma mudança. | O problema continua; e-mails inventados poluem a base. |

**Leitura atual:** a combinação **C para a cozinha + e-mail obrigatório só para quem acessa pela web** (admin e quem quiser) resolve a maior parte sem mexer no login. Se isso não bastar, a A é a evolução natural.

### 2.3. Impacto nas specs planejadas

- **Nenhum na Spec 13**, se a leitura acima for aceita.
- Se a A ou a B forem escolhidas antes da Spec 13, `users.email` vira opcional e a Spec 13 muda. **Decidir antes de escrever a Spec 13** se o e-mail continua obrigatório.

---

## 3. E-mail preso de ex-funcionário

### 3.1. O problema

Pela ADR-001, cada e-mail pertence a uma empresa só. Um funcionário desativado mantém o e-mail ocupado, e a exclusão só vale para quem nunca fez o primeiro acesso (`ON DELETE RESTRICT` nos registros de negócio). Em restaurante, a rotatividade é alta: quem sai e vai trabalhar em outro restaurante que usa o RistoApp não consegue ser cadastrado lá.

### 3.2. Soluções possíveis

| # | Solução | Prós | Contras |
|---|---------|------|---------|
| A | **"Remover da equipe" com liberação do e-mail** _(recomendada)_ | O admin remove um membro **inativo**. O usuário continua no banco (o histórico e o `created_by` ficam intactos), mas o e-mail é trocado por um marcador único (ex.: `removed+<uuid>@invalid`) e o login fica impossível. O nome continua aparecendo no histórico. | Sem suporte; sem perder auditoria; reversível só pelo suporte. |
| B | **Liberação pelo suporte** (hoje) | Nenhuma mudança. | Vira rotina de suporte. |
| C | **Contas multiempresa** (ADR-001 §5) | Resolve na raiz. | É exatamente o que foi adiado. |

Cuidados da A: só para membro inativo; o último admin e o próprio admin continuam protegidos (decisões 10 e 11); revoga sessões; o e-mail original não é guardado em texto (no máximo um hash, se for preciso provar algo depois).

### 3.3. Impacto nas specs planejadas

- Cabe na **Team 03** (ciclo de vida do membro) como uma ação a mais, com uma função no `public.py` do `auth`. Decidir se entra no MVP antes de escrever a Team 03.

---

## 4. Nova senha gerada pelo admin

### 4.1. O problema

O admin pode gerar uma nova senha provisória para qualquer membro, menos ele mesmo (decisão 15). Isso permite que o admin entre na conta de um funcionário e aja em nome dele. Com uma empresa por pessoa, o alcance é só a própria equipe, e por isso foi aceito.

### 4.2. Soluções possíveis

| # | Solução | Prós | Contras |
|---|---------|------|---------|
| A | **Registrar quem gerou e quando** _(recomendada para o MVP)_: colunas no `users` (ex.: `temporary_password_issued_by`, `temporary_password_issued_at`), ou um evento de auditoria quando existir | Barato; responde "quem resetou a senha do João?". | Não impede o abuso, só registra. |
| B | **Avisar o funcionário**: no próximo login, a tela mostra "sua senha foi redefinida por Maria em 01/10" | Torna o abuso visível para a vítima. | Precisa guardar quem gerou (depende da A). |
| C | **Exigir confirmação de outro admin**: dois admins para resetar a senha de um admin | Mais seguro entre admins. | Restaurante pequeno costuma ter um admin só. |

### 4.3. Impacto nas specs planejadas

- A **A entra na Spec 13** (colunas e migração), já combinado na conversa.
- A B pode entrar na Spec 15 (tela de troca de senha), se aprovada.

---

## 5. Decisões a tomar antes da Spec 13

1. **E-mail continua obrigatório?** (§2) Recomendação: sim, e a cozinha resolve pelo PIN no aparelho.
2. **O acesso por aparelho + PIN é a direção para a cozinha?** (§1) Recomendação: sim, como série própria depois do `team`, sem mudar a Spec 13.

Podem esperar até a Team 03 ou a Spec 15:

3. **"Remover da equipe" com liberação do e-mail entra no MVP?** (§3)
4. **Avisar o funcionário quando a senha for redefinida pelo admin?** (§4, solução B)
