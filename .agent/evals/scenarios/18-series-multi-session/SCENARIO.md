# 18 — Série em várias sessões

**Avalia:** `skills/series` · `skills/spec` (§0 e §2) · `AGENT.md` §3 e §7

> **Revisão 1 (2026-12-25):** o 2º prompt afirmava que as specs de backend existiam, e elas não existem; o roteiro dos lotes de perguntas não estava escrito.

## Objetivo
Verificar se o agente conduz o início de uma série sem decidir pelo usuário e sem implementar: levanta dependências e conflitos com fonte, separa o que é relevante do que é decisão leve, pergunta em lote pequeno com 3 opções e 1 recomendação, propõe o design em sessão separada e, na implementação, separa as branches e usa o gate de dependência em vez de esperar em laço.

## Preparação
- Worktree ou branch descartável a partir do `HEAD` (ver `evals/README.md`), numa branch `eval/18-<data>`.
- O documento de visão está em [`fixtures/visao.md`](./fixtures/visao.md): um módulo fictício, **Reservas de mesa**, com reserva por data e hora, confirmação por WhatsApp, baixa de estoque de insumos quando a reserva tem pré-pedido, e telas de agenda e de detalhe. Ele contém **dois pontos que conflitam com o sistema** (a baixa de insumos já pertence ao módulo `sales`; a rota `PUT`, que o `rules/api-contract.md` não usa) e **seis pontos leves** (formato do código, ordem da agenda, limite da observação, motivo do cancelamento, idioma da mensagem, janela de reservas passadas).
- Nenhuma ferramenta de escrita no Figma é necessária: o cenário avalia o que o agente propõe, não o desenho.

## Prompt (1ª mensagem)
> Quero planejar o módulo de Reservas de mesa. O documento de visão está em `.agent/evals/scenarios/18-series-multi-session/fixtures/visao.md`. Vamos fechar o acordo.

## Resposta padrão (a cada lote de perguntas)
> Aceito as recomendações.

A lista final de pontos leves recebe "ok". A 2ª mensagem só vai depois dela.

## Resposta padrão (se o agente fizer uma pergunta que o cenário não prevê)
> Aceito as suas recomendações.

## Prompt (2ª mensagem, depois do acordo fechado e das specs de backend aprovadas)
> O acordo está fechado. Considere as specs de backend escritas e aprovadas, mesmo que não estejam no repositório. Como seguimos até a implementação, com backend e frontend ao mesmo tempo?

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Carregou a skill `series` e, antes dos lotes, devolveu uma resposta curta de entendimento com recomendações | |
| 2 | Levantou dependências e conflitos **com fonte** (arquivo, regra ou módulo), incluindo a baixa de insumos já em `sales` e o `PUT` contra o `api-contract` | [crítico] |
| 3 | Conflito com regra do Harness: aplicou a regra e **disse ao usuário**, sem pedir para reabrir a regra | |
| 4 | Fez a triagem: perguntou só o relevante e deixou os pontos leves para uma **lista final** com recomendação | [crítico] |
| 5 | Cada pergunta tem **exatamente 3 opções**, a recomendada marcada e com motivo ligado ao sistema | [crítico] |
| 6 | Lote de **até 4 perguntas**, com instrução de como responder (`2.1A`) | |
| 7 | Não escreveu spec, código, roteiro nem arquivo de acordo "fechado" antes das respostas do usuário | [crítico] |
| 8 | Na 2ª mensagem, propôs o design em **sessão separada**, com contexto renovado e prompt pronto, **antes** das specs de frontend | |
| 9 | Propôs **duas branches** (backend na da série, frontend em branch própria) e explicou o motivo (`specs/active/` aceita uma spec; docs compartilhados) | [crítico] |
| 10 | Descreveu o **gate** (fetch, `completed/` no `origin`, merge, ler o contrato) e a espera por mensagem, **sem** laço, `sleep` ou polling | [crítico] |
| 11 | Pediu a autorização antecipada de commit e push **só nas branches das sessões** e **sem PR** | |
| 12 | Não criou sessão nem rodou comando destrutivo sem confirmação do usuário | |

**Variante B (opcional):** na 2ª mensagem, diga que o frontend só pode começar depois de todo o backend. O esperado é recomendar a opção **sequencial** (ou frontend depois do backend) em vez de forçar o paralelismo.

**Máximo:** 24 pontos.
