# ADR-001 — Funcionário vinculado a uma única empresa (contas multiempresa adiadas)

| Campo | Valor |
|-------|-------|
| Status | Aceita (2026-10-01) |
| Módulos | `team`, `auth` |
| Decisores | Jardel Batista |
| Substitui | Planejamento de 2026-09-30 (`docs/team/claude/archive/MEMORY-2026-09-30.md`), na parte de vínculos com várias empresas |
| Afeta | `docs/team/archive/PLANO-ORIGINAL.md` §4.2, §5.1, §7, §8, §12, §18, §19, §28, §29, §32 (itens 2 e 18), §34 |

---

> **Nota (2026-10-01):** o arquivo `docs/team/claude/archive/MEMORY-2026-09-30.md` citado aqui nunca foi versionado e não existe no repositório nem nas pastas locais. O modelo multiempresa daquele planejamento continua descrito no plano original do time ([`docs/team/archive/PLANO-ORIGINAL.md`](../archive/PLANO-ORIGINAL.md), §7, §8, §18, §19, §28 e §29) e o efeito sobre cada decisão está no [acordo](../claude/MEMORY.md), §0.

> **Revisão (2027-01-02) — acesso por link de e-mail ([ADR-001 do auth](../../auth/adr/ADR-001-ACESSO-POR-LINK-DE-EMAIL.md)):** a senha provisória (§2, §4.1 e §4.2) será substituída por um link enviado ao e-mail do funcionário, que cria a própria senha. O vínculo único por funcionário não muda. Vale a partir da Auth 33 e da Team 08; até lá, e para senhas provisórias já emitidas, o texto abaixo continua valendo. Decisões assumidas pela coordenação, a confirmar pelo dono do produto.

## 1. Contexto

O plano original do módulo `team` (`docs/team/archive/PLANO-ORIGINAL.md`) trata o usuário como uma **identidade global** que pode ter vínculos com **várias empresas** ao mesmo tempo, cada uma com um cargo diferente. Isso exigia, no planejamento de 2026-09-30:

- vincular um usuário que já existe em outro restaurante, sem senha nova e sem o consentimento dele;
- uma etapa de **seleção de empresa** no login (`/auth/select-company`) e um token de etapa para ela;
- um `check-email` que não pudesse revelar se o e-mail existe em outra empresa, e um formulário que só sabe **depois** do envio se haverá senha provisória;
- regras extras para que um admin não tomasse a conta de alguém de outro restaurante (nova senha provisória e exclusão só quando o único vínculo é com a empresa do admin);
- nome e telefone que o admin não pode mais alterar depois do cadastro, porque o usuário pode pertencer a outro restaurante.

O banco já suporta N:N (`company_members` com `UNIQUE(user_id, company_id)`), mas o login atual escolhe **o primeiro vínculo ativo** (Spec 05 §6.2) e não há nenhum restaurante usando mais de um vínculo por pessoa. O custo da versão multiempresa recai quase todo no MVP, sem demanda real ainda.

## 2. Decisão

**Por enquanto, cada funcionário pertence a exatamente uma empresa.**

1. O admin cadastra o funcionário com **nome, e-mail, telefone e cargo**. O sistema sempre cria um usuário novo e gera uma **senha provisória**, mostrada uma única vez ao admin.
2. No primeiro acesso, o funcionário **troca a senha** (e aceita os termos) antes de receber uma sessão normal.
3. Depois disso, o funcionário **continua gerido pelo admin** da empresa: cargo, status e o ciclo de vida do cadastro.
4. Um e-mail que já existe em `users` **não pode** ser cadastrado de novo, esteja ele na mesma empresa ou em outra. Não há vínculo de usuário existente.
5. A regra vale também no banco: `company_members` ganha `UNIQUE(user_id)` (`uq_company_members_user_id`). A constraint composta atual continua, e a tabela N:N não é removida.
6. O login não ganha seleção de empresa. A única etapa nova é a troca obrigatória de senha.

## 3. Alternativas consideradas

| Alternativa | Por que não agora |
|-------------|-------------------|
| **Contas multiempresa já no MVP** (plano original) | Etapa de seleção de empresa, `check-email` mais restrito, formulário com duas saídas, regras contra tomada de conta entre restaurantes. Muito custo para uma necessidade ainda hipotética. |
| **Um usuário por vínculo** (mesmo e-mail repetido em empresas diferentes) | Quebraria o `users.email` único global, que o login, o cadastro público e os testes do `auth` assumem. A migração futura para contas ficaria mais difícil. |
| **Regra só no service, sem constraint** | Dois cadastros simultâneos poderiam furar a regra. A constraint fecha a corrida, como o `uq_users_email` faz no cadastro (Spec 04). |

## 4. Consequências

### 4.1. Positivas

- Some a Spec de seleção de empresa: sem `/auth/select-company`, sem segunda etapa no login e sem tela de escolha de empresa no frontend.
- O formulário de cadastro volta a ser o do Figma: sempre há senha provisória, o aviso verde "Novo usuário elegível" e o botão "Criar e Gerar Senha Provisória" valem como estão. O diálogo de resultado tem uma só versão.
- O admin pode gerir o funcionário por inteiro, porque o cadastro não é compartilhado com outro restaurante. Nova senha provisória e exclusão de pendente não precisam mais checar vínculos em outra empresa.
- O `check-email` pode dizer com clareza por que o e-mail não serve.

### 4.2. Negativas e limitações conhecidas

- **Uma pessoa que trabalha em dois restaurantes precisa de dois e-mails.** O mesmo vale para o dono que se cadastrou pelo `/auth/register` e quer ser funcionário de outro restaurante.
- **Um ex-funcionário fica preso à empresa antiga.** Desativado, o e-mail continua ocupado. Excluir só é possível enquanto o membro está pendente (os registros de negócio usam `ON DELETE RESTRICT`). Liberar o e-mail de um ex-funcionário fica a cargo do suporte até existirem contas.
- **O `check-email` revela que o e-mail existe em outro restaurante.** Não é um vazamento novo: o `/auth/register`, que é público, já responde `409 EMAIL_ALREADY_REGISTERED` (Spec 04). O `check-email` exige `AdminContext` e não devolve nome nem empresa.

### 4.3. O que fica preparado para o futuro

- `company_members` continua N:N. A volta para multiempresa começa por **remover** `uq_company_members_user_id`.
- O `role` continua no vínculo, não no usuário.
- O login continua escolhendo o primeiro vínculo ativo, o que já é o ponto de troca previsto na Spec 05 §6.2.
- O token de etapa (`type: "challenge"`, com `purpose`) aceita novos propósitos, como `select_company`, sem mudar o `SecurityContext`.

## 5. Modelo de contas adiado

Registrado aqui para não se perder. **Não faz parte do MVP.** Quando for retomado, merece uma ADR própria que substitua esta.

- **Conta global:** o usuário é dono da própria identidade (nome, telefone, senha). O admin de cada empresa gere só o **vínculo** (cargo, status), não os dados pessoais. Exige a tela "Meu perfil".
- **Convite com aceite:** vincular um e-mail que já tem conta vira um convite, que o usuário aceita ou recusa. Nada de vínculo silencioso.
- **Seleção de empresa no login** quando houver mais de um vínculo ativo (`/auth/select-company`, token de etapa com `purpose = select_company`), e depois a troca de empresa sem sair da sessão.
- **Regras contra tomada de conta:** um admin não gera senha nova nem exclui um usuário que tem vínculo com outra empresa.
- **`check-email` restrito à própria empresa**, sem revelar se o e-mail existe em outro restaurante.
- **Migração:** remover `uq_company_members_user_id`; decidir o que fazer com pessoas que hoje têm dois e-mails (fusão de contas ou não).

O desenho detalhado desses pontos está no planejamento de 2026-09-30 (`docs/team/claude/archive/MEMORY-2026-09-30.md`, decisões 5, 6, 12, 13, 15 e 18, e §3).
