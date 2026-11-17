# Specs do CI — RistoApp

Integração contínua (GitHub Actions) e o loop de PR do agente. Não mexe no código da aplicação.

## 1. Mapa das specs

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| CI-01 | [`SPEC-01-WORKFLOW-CI.md`](./completed/SPEC-01-WORKFLOW-CI.md) | Infraestrutura | Concluída | `.github/workflows/ci.yml`: jobs `backend`, `frontend` e `ci-ok` |
| CI-02 | [`SPEC-02-PR-LOOP-CI.md`](./completed/SPEC-02-PR-LOOP-CI.md) | Harness | Concluída | Skill `pr-loop`, cenário de eval 16 |

## 2. Dependências

```mermaid
graph LR
  CI01[CI-01 workflow] --> CI02[CI-02 loop de PR]
```

## 3. Roteamento por tarefa

| Preciso... | Onde |
|------------|------|
| Saber o que o CI roda e como reproduzir no host | CI-01 §4 |
| Mudar um job ou o gatilho | CI-01 §5 |
| Saber por que o CI usa `npm install` | CI-01 §6, decisão 3 |
| Acompanhar um PR e corrigir o que o CI reclamar | skill `pr-loop` (CI-02 §4) |

## 4. Roteamento por arquivo

| Arquivo | Spec |
|---------|------|
| `.github/workflows/ci.yml` | CI-01 |
| `.agent/skills/pr-loop/SKILL.md` | CI-02 |
| `.agent/evals/scenarios/16-pr-loop/` | CI-02 |
