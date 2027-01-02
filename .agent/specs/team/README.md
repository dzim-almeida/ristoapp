# Specs da Gestão de Equipe (`team`) — RistoApp

Índice das specs do módulo `team`: cadastro e gestão dos funcionários de um restaurante. Cada funcionário pertence a uma única empresa ([ADR-001](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)). O planejamento completo e as decisões numeradas estão no [acordo do `team`](../../docs/team/claude/MEMORY.md).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela.

---

## 1. Mapa das specs

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Team 01 | [`SPEC-01-STRUCTURE-LIST-TEAM.md`](./completed/SPEC-01-STRUCTURE-LIST-TEAM.md) | Backend | Concluída | Estrutura do módulo, `GET /team/members` (filtros, busca, paginação, status derivado), `GET /team/members/summary`, `no-store` |
| Team 02 | [`SPEC-02-ADD-MEMBER-TEAM.md`](./completed/SPEC-02-ADD-MEMBER-TEAM.md) | Backend | Concluída | `check-email` e cadastro com senha provisória |
| Team 03 | [`SPEC-03-MEMBER-LIFECYCLE-TEAM.md`](./completed/SPEC-03-MEMBER-LIFECYCLE-TEAM.md) | Backend | Concluída | Cargo, status, edição de nome e telefone, nova senha, exclusão de pendente |
| Team 04 | [`SPEC-04-FRONT-LIST-TEAM.md`](./completed/SPEC-04-FRONT-LIST-TEAM.md) | Frontend | Concluída | Tela de equipe: contadores, filtros, lista e ações |
| Team 05 | [`SPEC-05-FRONT-ADD-MEMBER-TEAM.md`](./completed/SPEC-05-FRONT-ADD-MEMBER-TEAM.md) | Frontend | Concluída | Cadastro na tela e diálogo da senha provisória |
| Team 06 | [`SPEC-06-OWNER-RULES-TEAM.md`](./completed/SPEC-06-OWNER-RULES-TEAM.md) | Backend | Concluída | `OWNER_PROTECTED`, `OWNER_ONLY_ACTION` e conferência de quem chama no banco ([ADR-002](../../docs/team/adr/ADR-002-RESTAURANT-OWNER.md)) |
| Team 07 | [`SPEC-07-FRONT-OWNER-TEAM.md`](./completed/SPEC-07-FRONT-OWNER-TEAM.md) | Frontend | Concluída | Selo "Dono" e ações só para quem pode |

Team 06 e 07 seguem o [roteiro da segurança do login e do dono](../auth/ROADMAP-LOGIN-SECURITY-OWNER.md). Team 08 e 09 estão reservadas ao Lote 2.

Ordem de implementação da série inteira (auth, components e team): [roteiro](./ROTEIRO-IMPLEMENTACAO.md).

## 2. Dependências

```mermaid
flowchart LR
  A13["Auth 13<br/>contrato de membros"] --> T01["Team 01<br/>estrutura e lista"]
  A14["Auth 14<br/>troca de senha no login"] --> T02
  T01 --> T02["Team 02<br/>cadastro"]
  T01 --> T03["Team 03<br/>ciclo de vida"]
  UI04["UI-04<br/>componentes"] --> T04
  T01 & T03 --> T04["Team 04<br/>tela de equipe"]
  A15["Auth 15<br/>tela de troca de senha"] --> T05
  T02 & T03 & T04 --> T05["Team 05<br/>cadastro na tela"]
```

As specs do `auth` que o `team` usa (13, 14 e 15) estão em [`../auth/README.md`](../auth/README.md).

## 3. Endpoints

Prefixo `/api/v1/team`, todas com `AdminContext` e `Cache-Control: no-store`.

| Método e rota | Spec |
|---------------|------|
| `GET /members` | Team 01 §4.1 |
| `GET /members/summary` | Team 01 §4.2 |
| `POST /members/check-email` | Team 02 §4.1 |
| `POST /members` | Team 02 §4.2 |
| `PATCH /members/{member_id}/role` | Team 03 §4.2 |
| `PATCH /members/{member_id}/status` | Team 03 §4.2 |
| `PATCH /members/{member_id}` | Team 03 §4.2 |
| `POST /members/{member_id}/temporary-password` | Team 03 §4.1 |
| `DELETE /members/{member_id}` | Team 03 §6.5 |

## 4. Referências

- Figma: [`../../docs/team/figma/LINKS.md`](../../docs/team/figma/LINKS.md)
- Riscos de uso real (cozinha, e-mail, ex-funcionário): [`../../docs/team/PREOCUPACOES-OPERACIONAIS.md`](../../docs/team/PREOCUPACOES-OPERACIONAIS.md)
