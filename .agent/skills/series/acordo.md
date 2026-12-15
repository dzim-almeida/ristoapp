# Fase 1 — Fechar o acordo

> Parte da skill [`series`](./SKILL.md). O arquivo do acordo e o modelo dele vêm da skill [`spec`](../spec/SKILL.md) §2.2. Aqui está **como conduzir a conversa**.

## 1. Entradas

1. O documento de visão do usuário (anexo), lido por inteiro.
2. As fontes da skill `spec` §1: `@/docs/{module}/README.md`, `SUMMARY.md` dos módulos tocados, `@/rules/`, o código dos arquivos que a série vai alterar.
3. Antes de perguntar qualquer coisa, devolva ao usuário **uma resposta curta**: o que entendeu e uma recomendação para melhorar o acordo. Só siga depois do aceite.

## 2. Levantar dependências e conflitos

Cada item leva a **fonte** (arquivo, spec, regra). Sem fonte é suposição: confira no código.

| Tipo | O que é | Exemplo |
|------|---------|---------|
| **Dependência** | Módulo, contrato público ou componente que a série precisa e que existe, não existe ou é de outro dono | "o saldo vem do `inventory` pelo `public.py`", "a rota de ajuste já existe em Movimentações" |
| **Conflito** | A proposta contradiz o sistema, uma regra, uma decisão anterior ou outra parte da própria proposta | "baixa de insumo na contagem **e** em vendas", "a spec pede `PUT` e o `api-contract` não tem `PUT`" |

Conflito com regra do Harness: vale a regra. Registre como revisão do acordo e **diga ao usuário**, sem reabrir a regra por conta própria.

## 3. Triagem: o que vai ao usuário

Pergunte **só** o que passa num destes testes:

- muda **arquitetura** ou a fronteira entre módulos;
- muda **dados** (tabela, constraint, o que é gravado ou calculado);
- muda **segurança**, papéis ou isolamento de tenant;
- muda o **contrato da API** ou de outro módulo;
- muda o **escopo de negócio** (o que a funcionalidade faz ou deixa de fazer);
- é **difícil de reverter** depois de implementado.

O resto é **decisão leve**: você escolhe a recomendação, **não pergunta**, e lista no fim (§6).

## 4. Formato do lote

- **Lote pequeno:** até 4 perguntas, do mesmo tema. Nunca uma lista de vinte.
- **Cada pergunta tem exatamente 3 opções**, a **A** é a recomendada. Se só há uma saída razoável, é decisão leve, não pergunta. Se há mais de três, mantenha as três mais relevantes e diga que as demais foram descartadas e por quê (uma linha).

```markdown
### 2.1. <Título curto do problema>

**Problema.** <1 a 2 frases, com a fonte: arquivo, spec ou regra.>

| Opção | O que é | Ganha | Custa |
|-------|---------|-------|-------|
| **A ✅ recomendada** | ... | ... | ... |
| B | ... | ... | ... |
| C | ... | ... | ... |

**Recomendação: A**, porque <motivo ligado ao sistema, não genérico>.
```

- Feche o lote dizendo como responder: "responda como `2.1A, 2.2C`; sem resposta, valem as recomendações".
- Se o usuário pedir para explicar um problema, **explique em linguagem de negócio com um exemplo concreto** e só então repita a pergunta, sem mudar as opções.
- Se o usuário escolher outra opção ou contestar, adote a dele e marque a decisão como **(corrigido)** no acordo.
- Uma resposta do usuário pode mudar as perguntas seguintes: **refaça a triagem** a cada lote.

## 5. Ordem dos lotes

1. **Papel e escopo da funcionalidade** (o que ela faz e **o que não faz**, ex.: se escreve ou só informa).
2. **Dados e regras de negócio.**
3. **Agenda, fluxos e papéis.**
4. **Telas e navegação** (alimenta a fase 3, o design).

Um conflito do lote 1 que o usuário resolver pode derrubar perguntas dos lotes seguintes. Por isso o lote 1 vem sozinho.

## 6. Decisões leves

Depois dos lotes críticos, entregue **uma lista numerada**, cada item em uma linha: decisão, recomendação, motivo. Peça "ok" em bloco ou as exceções. Só depois de confirmadas elas entram no acordo, agrupadas na seção "Regras de detalhe".

## 7. Registrar e fechar

1. Escreva `@/docs/{module}/ACORDO.md` pelo modelo da skill `spec` §2.2. Decisão numerada **nunca muda de número**; removida, fica riscada com o motivo.
2. Premissa que contraria o `AGENT.md`, uma regra ou módulo implementado: ADR (skill `spec` §2.3).
3. O acordo termina com: **telas e estados** (insumo do design), **endpoints e erros**, **mapeamento das specs** (ordem, camada, dependências) e **pontos pendentes**.
4. Marque "Status: fechado" só quando o usuário confirmar os lotes críticos **e** as decisões leves.
5. Dê ao usuário o resumo: decisões críticas por número, decisões leves por lista, pendentes, e a próxima fase (specs de backend, **sem** roteiro ainda).

## 8. Checklist

- [ ] Resposta curta de entendimento aceita antes dos lotes.
- [ ] Toda dependência e todo conflito com fonte.
- [ ] Todo lote com ≤ 4 perguntas, 3 opções cada, A recomendada, só o relevante.
- [ ] Decisões leves listadas e confirmadas em bloco.
- [ ] Mudanças de recomendação marcadas **(corrigido)**; conflitos com regra registrados como revisão.
- [ ] `ACORDO.md` com status "fechado" e lista de telas e estados para o design.
