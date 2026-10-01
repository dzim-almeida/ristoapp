# Specs da Gestão de Equipe (`team`) — RistoApp

Índice das specs do módulo `team`: cadastro e gestão dos funcionários de um restaurante. Cada funcionário pertence a uma única empresa ([ADR-001](../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md)). O planejamento completo e as decisões numeradas estão no [acordo do `team`](../../docs/team/claude/MEMORY.md).

**Como usar este índice:** encontre a spec na tabela abaixo e abra só ela. As specs são escritas e aprovadas **uma por vez**.

---

## 1. Mapa das specs

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| Team 01 | [`SPEC-01-STRUCTURE-LIST-TEAM.md`](./SPEC-01-STRUCTURE-LIST-TEAM.md) | Backend | Backlog (em revisão) | Estrutura do módulo, `GET /team/members` (filtros, busca, paginação, status derivado), `GET /team/members/summary`, `no-store` |
| Team 02 | _a escrever_ | Backend | — | `check-email` e cadastro com senha provisória |
| Team 03 | _a escrever_ | Backend | — | Cargo, status, edição de nome e telefone, nova senha, exclusão de pendente |
| Team 04 | _a escrever_ | Frontend | — | Tela de equipe: contadores, filtros, lista e ações |
| Team 05 | _a escrever_ | Frontend | — | Cadastro na tela e diálogo da senha provisória |

## 2. Dependências

```mermaid
flowchart LR
  A13["Auth 13<br/>contrato de membros"] --> T01["Team 01<br/>estrutura e lista"]
  A14["Auth 14<br/>troca de senha no login"] --> T02
  T01 --> T02["Team 02<br/>cadastro"]
  T01 --> T03["Team 03<br/>ciclo de vida"]
  UI04["UI-04<br/>componentes"] --> T04
  T01 & T03 --> T04["Team 04<br/>tela de equipe"]
  T02 & T03 & T04 --> T05["Team 05<br/>cadastro na tela"]
```

As specs do `auth` que o `team` usa (13, 14 e 15) estão em [`../auth/README.md`](../auth/README.md).

## 3. Endpoints

Prefixo `/api/v1/team`, todas com `AdminContext` e `Cache-Control: no-store`.

| Método e rota | Spec |
|---------------|------|
| `GET /members` | Team 01 §4.1 |
| `GET /members/summary` | Team 01 §4.2 |

## 4. Referências

- Figma: [`../../docs/team/figma/LINKS.md`](../../docs/team/figma/LINKS.md)
- Riscos de uso real (cozinha, e-mail, ex-funcionário): [`../../docs/team/PREOCUPACOES-OPERACIONAIS.md`](../../docs/team/PREOCUPACOES-OPERACIONAIS.md)
