# Roteiro de implementação — Revisão das fichas técnicas

_Criado em 2026-12-30. As dez specs foram aprovadas pelo usuário em 2026-12-30. Implementada em 2026-12-30 e [integrada com a importação](../../docs/tech-spec/RELATORIO-INTEGRACAO.md) no mesmo dia. Falta só a Tech-spec 37 §6.7, que espera a Sales 24._

Série do [acordo da revisão](../../docs/tech-spec/ACORDO-REVISAO-FICHAS.md), com a [ADR-005](../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md).

---

## 1. Antes de começar

> **Revisão 1 (2026-12-30), ordem do usuário:** a série começou **sem esperar** `feat/recipes-import-remodel` e `feat/dashboard` (ainda fora da `develop`, e a importação sendo implementada em outra sessão). Ela parte da `develop` em `45f0734e` mais a branch das specs, na `feat/recipes-review`. Os itens 1 e 2 abaixo passam para a integração. Ficam **fora** desta implementação e vão para o relatório da importação (`docs/tech-spec/RELATORIO-AJUSTES-IMPORTACAO.md`): a Tech-spec 34 inteira, a Tech-spec 35 §6.3, a Tech-spec 37 §6.7 e o que na Tech-spec 32 e 38 depende de `write_recipe`, `single_dish.py` e `SingleDishNotice`. Os passos 5, 6 e 7 continuam sem poder chegar separados à `develop`: a `feat/recipes-review` não é integrada sem a importação com os nomes novos.

1. **Integrar na `develop`** `feat/recipes-import-remodel` (Inventory 68, Tech-spec 25 a 30) e `feat/dashboard` (Sales 23 e 24, Tech-spec 24, Inventory 66 e 67, Production 27). As duas resolvem o erro de custo do prato com rendimento maior que 1 e mexem nos mesmos arquivos desta série. Depois: `uv run alembic heads` tem de dar **uma** head ([aprendizado](../../docs/_shared/learn/2026-12-10-alembic-merge-point-downgrade-ambiguous.md)).
2. **Reconferir** arquivos e linhas das specs no código integrado. As specs foram escritas sobre a `develop` em `45f0734e`, lendo as duas branches.
3. **Importação em andamento:** ela termina e entra na `develop` com os nomes atuais. Não mexa na branch dela; os passos 6 e 7 corrigem os nomes depois, inclusive o que tiver mudado até lá (repetir as buscas da Tech-spec 35 §9).
4. **`feat/settings`**, se entrar antes, usa os números Tech-spec 17 e 18 e Inventory 27 e 28, que já existem aqui, e passa `HealthBands` ao custeio. As specs desta série não escrevem faixas em número, então só há conflito de código.

## 2. Branch e entrega

- Uma branch, `feat/recipes-review`, a partir da `develop`; um commit por spec concluída; **um PR** para a `develop`, só quando o usuário pedir.
- **Os passos 5, 6 e 7 nunca vão separados** para a `develop`: é o que garante o mesmo nome no Estoque e nas Fichas.
- Se for preciso publicar antes o conserto do custo incompleto, os passos 1 e 8 saem sozinhos, com os nomes de hoje. Isso é mudança de roteiro: combinar com o usuário.
- Na publicação, o backend (com a migração) vai antes do frontend.

## 3. Passos

```mermaid
flowchart LR
  T31["1. Tech-spec 31<br/>custo incompleto"] --> T36
  T32["2. Tech-spec 32<br/>histórico"] --> T33
  I69["3. Inventory 69<br/>excluir insumo"] --> T33["4. Tech-spec 33<br/>excluir ficha"]
  I70["5. Inventory 70<br/>nomes no backend"] --> T35
  T34["6. Tech-spec 34<br/>planilha"] --> T35["7. Tech-spec 35<br/>nomes nas telas"]
  T35 --> T36["8. Tech-spec 36<br/>lista"]
  T36 --> T37["9. Tech-spec 37<br/>formulário"]
  T37 --> T38["10. Tech-spec 38<br/>detalhe"]
  T33 --> T38
```

| # | Spec | Módulo | Camada | Skills | Pronto quando |
|---|------|--------|--------|--------|---------------|
| 1 | [Tech-spec 31](./completed/SPEC-31-INCOMPLETE-COST-LIST-DATA-TECH-SPEC.md) | `tech-spec` | Backend | `tdd` | 15 casos |
| 2 | [Tech-spec 32](./completed/SPEC-32-RECIPE-HISTORY-TECH-SPEC.md) | `tech-spec` | Backend | `tdd`, `migration` | 16 casos; importação de 200 fichas medida de novo |
| 3 | [Inventory 69](../inventory/completed/SPEC-69-DELETE-SEMI-PREPARED-INVENTORY.md) | `inventory` | Backend | `tdd` | 9 casos |
| 4 | [Tech-spec 33](./completed/SPEC-33-DELETE-RECIPE-TECH-SPEC.md) | `tech-spec` | Backend | `tdd`, `environment` | 15 casos, os 2 de concorrência com commits reais |
| 5 | [Inventory 70](../inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) | `inventory` | Backend | `tdd`, `migration` | 11 casos |
| 6 | [Tech-spec 34](./completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md) | `tech-spec` | Backend | `tdd` | 7 casos; suíte completa do backend |
| 7 | [Tech-spec 35](./completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md) | `tech-spec` | Frontend | `tdd` | 7 casos e as buscas da §9 limpas |
| 8 | [Tech-spec 36](./completed/SPEC-36-FRONT-LIST-TECH-SPEC.md) | `tech-spec` | Frontend | `tdd`, `design` | 13 casos |
| 9 | [Tech-spec 37](./completed/SPEC-37-FRONT-FORM-TECH-SPEC.md) | `tech-spec` | Frontend | `tdd` | 15 casos |
| 10 | [Tech-spec 38](./completed/SPEC-38-FRONT-DETAIL-TECH-SPEC.md) | `tech-spec` | Frontend | `tdd`, `design`, `verify` | 15 casos; suíte completa do frontend |

Cada uma termina com a skill `code-review`, no formato da §3 dela, antes do commit.

### Atenção

- **Passo 3:** o banco apaga lotes e lançamentos em cascata com o insumo. Quem protege é o código; escreva o caso 3 primeiro.
- **Passo 4:** a trava exclusiva é a **primeira** instrução. Prove que as duas ordens da corrida acontecem ([aprendizado](../../docs/_shared/learn/2026-12-23-concurrent-test-that-never-races.md)).
- **Passo 5:** o `downgrade` pede confirmação do usuário, mesmo no banco local (`AGENT.md` §6.2).
- **Passo 10:** mexe na leitura do cozinheiro e do aparelho, que hoje usam o formulário.

## 4. Verificação final ponta a ponta

Skill `verify`, pilha local, dados fictícios.

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Prato com um insumo sem custo; depois registrar uma entrada dele | "Custo incompleto" e fora da média; com a entrada, saúde e média aparecem |
| V2 | Preparo de 2,5 kg na lista, no detalhe e no insumo do Estoque | O mesmo custo por kg nos três |
| V3 | Cadastrar preparo errado com saldo inicial, excluir e recadastrar como prato com o mesmo nome | Some das Fichas e do Estoque; o código é novo |
| V4 | Excluir preparo com ordem cancelada, prato ligado a produto do caixa e preparo em outra ficha | Três motivos certos; "Inativar" funciona |
| V5 | Banco migrado com um grupo comum "Preparos" | Grupo de sistema "Preparos" e o comum "Preparos (comprados)"; filtros e contagem funcionam |
| V6 | Estoque, Grupos, Fichas, Nova Produção, Compras, Contagem e importação | Um só nome para cada coisa |
| V7 | Importar a planilha antiga já preenchida e a nova | A nova entra; a antiga é recusada, com o modelo novo (decisão do usuário, [Tech-spec 34](./completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md) revisão 1) |
| V8 | Mudar preço e composição | O histórico mostra pessoa, antes e depois |
| V9 | Digitar e sair pelo menu, por voltar e fechando a aba | Pergunta nas três |
| V10 | Duplicar prato e preparo | Só grava ao salvar; preparo sem estoque |
| V11 | Cozinheiro e aparelho | Leem o detalhe, sem R$ |
| V12 | Lista, formulário e detalhe em 390 px | Sem rolagem lateral na lista e no detalhe |

## 5. Fechamento

- Revisões pedidas na §8 de cada spec, `CHANGELOG` e `SUMMARY` de `tech-spec`, `inventory`, `production`, `stock-count` e `purchasing`, `docs/tech-spec/README.md` (termos), `AGENT.md` §1, READMEs de código e `check_harness.py`.
- **Produção:** antes da migração, o usuário roda a consulta da Inventory 70 §6.1 e avisa as empresas listadas. O agente não escreve no banco de produção.
