# Dashboard 08 — Campo do período

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [UI-22](../../components/completed/SPEC-22-DASHBOARD-BASE-UI.md) (`BasePopover`, `BaseDrawer` inferior, `useScreen`); [Dashboard 07](./SPEC-07-FRONT-FOUNDATION-DASHBOARD.md) |
| Bloqueia     | Dashboard 09 e 15 |
| Referência   | Figma [10 · Lista aberta](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2802), [10-1 · Personalizado](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-6421), [10-2 · Celular](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-14483) |

> **Revisão 1 (2026-12-31, implementação):** o campo mantém o botão na página enquanto outro período carrega, com o esqueleto dentro dele: trocar o botão pelo esqueleto perderia o foco. "Voltar para a lista" e "Cancelar" levam o foco à opção "Personalizado", porque a lista não tem título próprio. Sem nenhum mês com ciclo (primeira contagem), a parte de meses não aparece. Sem as duas contagens marcadas, o resumo diz "Escolha a primeira e a última contagem.". O botão, a opção e as setas do teclado ficaram em `PeriodButton.vue`, `PeriodOption.vue` e `arrow-keys.ts`. Os rótulos "CICLOS" e "MESES" seguem esta spec; os frames dizem "POR CICLO" e "POR MÊS".

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 17: os rótulos são "Por ciclo" e "Por mês", como nos frames.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 18: em janela baixa só as opções rolam, e a explicação do pé fica sempre visível, como já era no painel do celular.

---

## 1. Objetivo

Um campo só escolhe o período de toda a tela. Ele já mostra quais meses têm ciclo e quais contagens estão completas, para ninguém escolher um período vazio sem saber.

## 2. Escopo

**Dentro do escopo:** o campo, a lista, o passo "Personalizado", a versão de celular.
**Fora do escopo:** a página que usa o campo (09 e 15).

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/period/PeriodField.vue` | criar | Botão, popover ou painel inferior, troca entre os dois passos |
| `components/period/PeriodOptions.vue` | criar | A lista (§5) |
| `components/period/PeriodMonths.vue` | criar | Ano com setas e grade de 12 meses |
| `components/period/PeriodCustom.vue` | criar | Primeira e última contagem (§6) |
| `utils/custom-period.ts` | criar | Seleção do intervalo e contagem de ciclos |
| `*.test.ts`, `PeriodField.stories.ts`, `README.md` | criar / alterar | — |

## 4. Botão

Altura 44 px, borda `border`, raio 12 px, 14 px nas laterais, 10 px entre as partes: ícone `Calendar` (18 px), `periodTitle` (14 px, semibold), divisória de 1×16 px, `periodDates` (13 px, `text-body`), `ChevronDown` (18 px). Nome acessível: "Período: Novembro · 2 ciclos, 26/10 a 03/12". Abaixo de 640 px ocupa a largura toda, com as datas à direita. Título longo: uma linha, com reticências.

Carregando: esqueleto do tamanho do botão. `/periods` com erro: a página inteira mostra o erro (Dashboard 09 §7).

## 5. Lista

Painel de 440 px, alinhado à direita do botão. No celular, `BaseDrawer side="bottom"` com o título "Período".

| Parte | Conteúdo | Origem |
|-------|----------|--------|
| **CICLOS** | "Último ciclo" + "09/11 a 03/12" | `last_cycle` |
| | "Últimos 3 ciclos" + datas | `last_3_cycles`; some com menos de 2 ciclos |
| | "Personalizado" + "Escolha a primeira e a última contagem", com `ChevronRight` | leva ao passo da §6; some com menos de 2 contagens completas |
| **MESES** | Ano com setas (32 px); 12 células em 3 colunas: mês e "2 ciclos" ou "sem ciclo" | `months`; mês ausente = "sem ciclo" |
| | "Últimos 3 meses" + "Setembro a novembro" | `last_3_months` |
| | "Ano" + "2026, até a última contagem completa" | `years`, o ano aberto nas setas |
| **CICLO EM ABERTO** | "Da última contagem até hoje" + "Desde 03/12, sem CMV" | `open_since` |

- Opção: 12×7 px de espaço, raio 10 px, título 14/18 medium e apoio 12/16. A escolhida tem fundo rosado, borda e texto vermelhos e `aria-pressed="true"`.
- As setas do ano param no primeiro e no último de `years`. Ano sem outro vizinho: seta desabilitada.
- Mês sem ciclo pode ser escolhido, menos os que ainda não chegaram e os anteriores ao primeiro mês da lista: a tela explica por que não há dado (Dashboard 09 §6).
- Rodapé com o período que está valendo: "Novembro · 2 ciclos completos" e "Dados de 26/10 a 03/12. Cada ciclo entra no mês em que tem mais dias." Por ciclo, a segunda linha é "O CMV só pode ser calculado entre duas contagens completas. Por isso, o período segue as datas das contagens, e não o mês."
- Clicar numa opção aplica e fecha. Sem nenhuma contagem completa, a lista mostra só "Desde o início do uso", escolhida, e o texto "Faça uma contagem completa para começar a acompanhar o CMV.".

## 6. Personalizado

Cabeçalho com voltar (`ArrowLeft`, "Voltar para a lista") e "Personalizado". Dois campos lado a lado, "Primeira contagem" e "Última contagem", com "CT-0012 · 12/10" ou "Escolha na lista". Embaixo, **CONTAGENS COMPLETAS**, da mais nova à mais antiga, em linhas de 44 px: código, data com ano e, nos extremos, "Primeira" e "Última" sobre vermelho cheio; as do meio, em fundo rosado. Contagem incompleta aparece apagada, com "Incompleta", e não pode ser escolhida.

- 1º clique marca a primeira; o 2º marca a última. Clicar numa contagem mais antiga que a primeira troca as duas de lugar. Com as duas marcadas, um novo clique recomeça.
- Resumo: "3 ciclos · 12/10 a 03/12" e "O CMV vai da primeira contagem escolhida até a última.". O número de ciclos conta as contagens do intervalo, menos a primeira, com `closes_cycle`. Com zero: "Nenhum ciclo completo entre as duas contagens.", e "Aplicar" fica desabilitado.
- "Cancelar" volta à lista sem mudar nada. "Aplicar" grava e fecha. Abrir com um período personalizado valendo já traz as duas marcadas.

## 7. Acessibilidade

Abrir leva o foco à opção escolhida. Setas ↑ e ↓ andam na lista e, na grade de meses, as quatro setas; `Enter` escolhe, `Esc` fecha. Trocar de passo leva o foco ao título do passo. O resumo do personalizado é `aria-live="polite"`.

## 8. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Botões com `aria-pressed`, e não um `listbox`: há grade, setas de ano e um segundo passo |
| D2 | Contagem incompleta aparece desabilitada, para explicar o buraco na sequência |
| D3 | Mês passado sem ciclo é clicável; futuro, não |

## 9. Critérios de aceite

- [x] Cada opção aplica o período certo, e o campo passa a dizer o nome e as datas dele.
- [x] Intervalo personalizado com contagem incompleta no meio conta só os ciclos completos.
- [x] Teclado do começo ao fim, sem mouse.
- [x] 390 px: painel inferior com rolagem, rodapé visível, sem rolagem horizontal.
- [x] Comparado com os frames 10, 10-1 e 10-2.

## 10. Casos de teste

**`utils/custom-period.test.ts`**
1. Primeiro e segundo clique; o segundo mais antigo inverte; o terceiro recomeça.
2. Ciclos do intervalo pelo `closes_cycle`, com uma incompleta no meio; duas vizinhas de um ciclo quebrado: zero.

**`PeriodField.test.ts`**
3. Botão com título, datas e nome acessível; abre no popover e, em `usePhone`, no painel inferior.
4. Aplicar fecha, emite o período e devolve o foco ao botão.

**`PeriodOptions.test.ts`**
5. Textos e datas de cada opção da fixture; a escolhida com `aria-pressed`.
6. Um ciclo só: sem "Últimos 3 ciclos"; `last_3_months` nulo: sem a opção.
7. `no_count`: só "Desde o início do uso" e o texto.
8. Rodapé por mês e por ciclo.

**`PeriodMonths.test.ts`**
9. "2 ciclos", "1 ciclo" e "sem ciclo"; mês futuro desabilitado; setas param nos limites.
10. Setas do teclado na grade.

**`PeriodCustom.test.ts`**
11. Incompleta desabilitada; extremos e meio marcados; resumo "3 ciclos · 12/10 a 03/12".
12. Zero ciclos: o aviso e "Aplicar" desabilitado. "Cancelar" não emite nada.
