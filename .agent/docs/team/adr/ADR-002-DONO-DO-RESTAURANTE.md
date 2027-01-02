# ADR-002 — Dono do restaurante como marcador do vínculo

| Campo | Valor |
|-------|-------|
| Status | Aceita com decisões assumidas (2027-01-02); pendente de confirmação do dono do produto (§5) |
| Módulos | `auth`, `team` |
| Afeta | `company_members`, `AuthResponse`, rotas de escrita de `/api/v1/team` |
| Mantém | [ADR-001](./ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) sem mudança: um vínculo por funcionário |

## 1. Contexto

O sistema só conhecia papéis (`admin`, `stockist`, `cook`). Quem cadastra o restaurante nasce `admin`, igual a qualquer admin criado depois. Na prática, um admin convidado podia rebaixar, desativar ou gerar uma senha provisória para o dono, **recebendo a senha na resposta**, e ficar com o restaurante. Como o papel vem do access token, um admin já removido ainda agia por até 15 minutos.

## 2. Decisão

1. O dono é um **marcador do vínculo**: `company_members.is_owner`. O papel dele continua `admin`.
2. O banco garante as invariantes: no máximo um dono por empresa (índice único parcial) e dono sempre admin ativo (`CHECK`).
3. Ninguém além do próprio dono altera o dono (`403 OWNER_PROTECTED`), e só o dono altera outro admin (`403 OWNER_ONLY_ACTION`).
4. Toda escrita do `team` confere **no banco** que quem chama é admin ativo; o papel do token deixa de bastar.
5. `is_owner` não vai no JWT: a API o expõe para a tela (`AuthResponse.company.is_owner`, `TeamMemberOut.is_owner`), e a regra lê sempre o banco.

## 3. Alternativas descartadas

| Alternativa | Por que não |
|-------------|-------------|
| Papel novo `owner` | Toda verificação `require_roles(ADMIN)` dos outros módulos teria de aceitar dois papéis; esquecer uma tiraria acesso do dono |
| `companies.owner_user_id` | Não garante, só com constraint, que o dono tem vínculo ativo de admin; o marcador no vínculo garante |
| Regra só no service | Um erro futuro em outro caminho de escrita volta a permitir o ataque; a constraint é a segunda barreira |

## 4. Consequências

- **Backfill:** o dono é o vínculo criado na mesma transação da empresa (`created_at` iguais), se ainda for admin ativo. Sem correspondência, a empresa fica **sem dono** e vai para revisão manual ([runbook](../RUNBOOK-DONO.md)); nada é adivinhado.
- **Empresa sem dono:** nenhum admin altera outro admin até o dono ser marcado. É a escolha segura: sem dono conhecido, não há a quem dar esse poder.
- Transferência de propriedade fica fora: hoje só pelo runbook.
- **Como reverter:** remover as regras do `team` e, numa migração nova, a coluna com as constraints.

## 5. Decisões assumidas (aguardam o dono do produto)

1. Admin não gerencia outro admin (cargo, status, dados, senha, exclusão).
2. Admin não edita nome nem telefone do dono.
3. Um dono por empresa; transferência fora do escopo.
4. Um admin que não é dono continua podendo **cadastrar ou promover** outro admin, como hoje; depois, só o dono o altera.
