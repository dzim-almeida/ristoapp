# Specs de Navegação (série NAV) — RistoApp

Specs das rotas da área autenticada: a rota-mãe com o `MainLayout`, uma rota por módulo do sistema, as telas provisórias dos módulos e o comportamento do router (título da aba, rolagem, recuperação de falhas de carregamento).

**Como usar este índice:** encontre a tarefa ou o arquivo nas tabelas abaixo e abra **só a spec e a seção indicadas**.

---

## 1. Mapa das specs

| Spec | Arquivo | Situação | O que entrega |
|------|---------|----------|---------------|
| NAV-01 | [`SPEC-01-MODULES-NAV.md`](./completed/SPEC-01-MODULES-NAV.md) | Concluída | Rotas dos seis módulos, `BaseEmptyState`, tela "em desenvolvimento", página não encontrada, destino pós-login, título da aba, rolagem e recuperação de arquivo ausente |

**Numeração:** mudanças futuras na estrutura de rotas (permissões por perfil, submenus) entram como NAV-02, NAV-03 etc.

---

### Série do `operational` (planejada)

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| NAV-02 | [`SPEC-02-DEVICE-AREA-NAV.md`](./completed/SPEC-02-DEVICE-AREA-NAV.md) | Frontend | Concluída | Cliente HTTP do aparelho em `shared/api` e rota-mãe `/dispositivo` |

### Série do `dashboard`

Ordem no [índice do Painel](../dashboard/README.md) §1.1.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| NAV-03 | [`SPEC-03-HOME-BY-ROLE-NAV.md`](./SPEC-03-HOME-BY-ROLE-NAV.md) | Frontend | Backlog (aprovada em 2026-12-31) | Página inicial por perfil e Painel só do admin |

## 2. Dependências

```mermaid
flowchart LR
  UI03["UI-03<br/>Layout principal"] --> NAV01["NAV-01<br/>Rotas dos módulos"]
  S12["Auth: Specs 10 e 12<br/>login, guarda, sessão"] --> NAV01
  NAV01 --> MOD["Specs de cada módulo<br/>(Painel, Estoque...)"]
```

| Spec | Depende de | Por quê |
|------|------------|---------|
| NAV-01 | UI-03 ([`../components/README.md`](../components/README.md)), Specs 10 e 12 ([`../auth/README.md`](../auth/README.md)) | Usa o contrato de `meta` e o `MainLayout`; altera o destino pós-login e a guarda de rotas |

Cada spec de módulo futura troca **só a view** do seu módulo (NAV-01, R1).

---

## 3. Roteamento por tarefa

| Preciso... | Onde |
|------------|------|
| Criar a rota de um módulo novo | NAV-01 §3, §10.1; contrato de `meta` na UI-03 §10.7 |
| Substituir a tela "em desenvolvimento" de um módulo | NAV-01 §10.1 (R1) |
| Saber para onde o usuário vai após o login | NAV-01 §10.6 |
| Mudar o título da aba, a rolagem ou a recuperação de arquivo ausente | NAV-01 §10.7 |
| Mostrar um aviso de área vazia | NAV-01 §10.3 (`BaseEmptyState`) |

## 4. Roteamento por arquivo

| Arquivo | Spec |
|---------|------|
| `frontend/src/features/auth/route.ts`, `composables/useLogin.ts`, `useRegister.ts`, `views/ForbiddenView.vue` (destino = Painel) | NAV-01 §10.6 (revisão 3) |
| `frontend/src/features/{dashboard,inventory,movements,stock-count,purchasing,settings}/` (`route.ts` + `views/`) | NAV-01 §3, §10.1 |
| `frontend/src/AppShell.stories.ts` | NAV-01 §11 (revisão 3) |
| `frontend/src/router.ts` (rota-mãe, `createAppRouter`) | NAV-01 §10.2, §10.7 (revisão 3) |
| `frontend/src/shared/layout/MainLayout/ModuleUnderConstruction.vue`, `NotFoundView.vue` | NAV-01 §10.4, §10.5 |
| `frontend/src/shared/components/BaseEmptyState/` | NAV-01 §10.3 |

## 5. Referências de design

Itens e ícones da navegação: "Aside - LeftSidebar (Light)" em [`../../docs/components/figma/`](../../docs/components/figma/). A tela "em desenvolvimento" não tem Figma (NAV-01, D1).
