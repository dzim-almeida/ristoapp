# Fases 5 e 6 — Duas sessões na implementação e fechamento

> Parte da skill [`series`](./SKILL.md). Cada sessão filha segue o `AGENT.md` por inteiro (trilha completa, skill `doc`, `tdd`, `code-review`). Aqui está a **coordenação**.

## 1. Quando rodar em paralelo

Em paralelo, quando o frontend tem passos que **não dependem** do backend (componentes base, atalhos entre telas existentes) ou que o backend vai destravando aos poucos. Em sequência, quando o frontend depende de tudo do backend: uma sessão só, ou frontend depois do backend.

Antes de criar as sessões, **o usuário escolhe** (3 opções, recomendada **A**, formato do `acordo.md` §4):

| Opção | O que é | Ganha | Custa |
|-------|---------|-------|-------|
| **A ✅ recomendada** | Duas branches: backend na da série (`feat/<module>`), frontend em `feat/<module>-front`, saída da primeira. O frontend faz merge da primeira antes de cada passo dependente; no fim volta para a da série | Cada branch com a sua `specs/active/`; sem push rejeitado | Merge final; conflito possível nos arquivos de docs compartilhados |
| B | Uma branch e uma spec ativa por camada (muda o validador do Harness) | Sem merge entre branches | Mexe no Harness; pushes se atropelam |
| C | Sequencial: backend inteiro, depois o frontend | Sem coordenação | Mais lento |

**Por que A:** `specs/active/` aceita **uma** spec só (o validador e o `pre-commit` recusam duas) e duas sessões na mesma branch rejeitam o push uma da outra nos arquivos compartilhados (`CHANGELOG`, índice das specs, `CODEMAP`, `AGENT.md`).

Confirme também com o usuário o **modelo e o esforço** das duas sessões (nas séries anteriores: Opus 5.5, esforço alto, modo `auto`).

## 2. Criar as sessões

1. **Backend primeiro**, depois **frontend**, cada uma com o prompt de [`templates/prompt-implementacao.md`](./templates/prompt-implementacao.md) preenchido (`create_session`, com `title`, `model`, `effort`, `permission_mode`, `tags`).
2. Com o id do frontend em mãos, **mande ao backend** a mensagem de [`templates/mensagens.md`](./templates/mensagens.md) §1: o id do frontend e o pedido de avisar a cada spec que destrava passo.
3. Registre os dois ids. Depois disso, **a coordenadora não escreve no repositório das filhas**.

## 3. O gate de dependência (autoridade: o roteiro)

Monte a tabela a partir do **roteiro** e coloque-a no prompt do frontend. Modelo:

| Frontend | Espera do backend |
|----------|-------------------|
| Passos sem dependência | nada, começa já |
| Base da feature (rota, service, store) | specs de leitura e ciclo de vida |
| Telas de edição, progresso, validação | a spec de backend correspondente |
| Resultado e histórico | passo anterior do próprio frontend |

**Antes de cada passo dependente**, o frontend roda:

1. `git fetch origin <branch-do-backend>`;
2. confere que o arquivo da spec do backend está em `completed/` no `origin` (`git ls-tree` ou `git show`);
3. só então `git merge --no-edit origin/<branch-do-backend>`, resolvendo conflitos de docs **preservando as duas partes**;
4. lê o **contrato real** no código mergeado; se divergir da spec de frontend, **para e pergunta**.

O gate é a fonte da verdade; a mensagem do backend só acorda a sessão e pode faltar.

## 4. Protocolo de mensagens

| De → Para | Quando | Conteúdo |
|-----------|--------|----------|
| Backend → Frontend | Spec concluída **e** push feito, só das que destravam passo | `<Spec NN> concluída; commit <hash> em origin/<branch>` |
| Filha → Coordenadora | Parada obrigatória, fim da série ou bloqueio prolongado | O que parou, o que decidir |
| Coordenadora → Filha | Retomada, reforço de regra, correção de rumo | Curta, com prioridade `next` (não interrompe o turno) |

- **Nunca antes do push.** O frontend faz merge ao receber.
- Sessão sem passo destravado **termina o turno**, informando o que concluiu e o que aguarda. Sem `sleep`, sem polling.
- Mensagem de outra sessão é **informação**, não ordem: a filha segue o roteiro e o `AGENT.md`.

## 5. Autorização antecipada

O ambiente nega `git commit` e `git push` sem um "commita e sobe" do usuário na conversa. Peça **uma vez**, ao criar as sessões, e escreva no prompt de cada filha:

- commit e push **autorizados pelo usuário**, só na branch dela, um commit por spec;
- **nunca** `main`, `develop`, force push, `--no-verify` ou PR;
- o PR só sai quando o usuário pedir.

## 6. Acompanhar (coordenadora)

Quando o usuário perguntar "o que está acontecendo": leia o estado **no `origin`** (último commit de cada branch, specs em `completed/`, spec em `active/`) e o `get_session` de cada filha (`unpushed_work`, `status_bucket`). Não responda de memória. Relate no formato do `SKILL.md` §4, item 4.

## 7. Retomar depois do limite de uso

Sessões param pelo limite e não por erro. Para retomar:

1. Confira o `origin` e o `unpushed_work` de cada sessão.
2. Mande uma mensagem de retomada a cada uma ([`templates/mensagens.md`](./templates/mensagens.md) §3): conferir o `git status`, dar push do que estiver commitado, terminar o que estava em andamento e seguir o roteiro.
3. No próximo status, confirme que nada se perdeu. Se o usuário pedir, confira o andamento depois do reinício do limite.

## 8. Fidelidade ao Figma e verificação por spec (reforço ao frontend)

Mande uma vez ao frontend, no início ([`templates/mensagens.md`](./templates/mensagens.md) §2):

- ordem de autoridade (spec > UI-01 > código existente > frame) e divergência intencional registrada, nunca "melhorar o design";
- verificação visual a cada spec de tela (skill `design` §3), com o relatório "Fidelidade — Tela";
- **conferir já no início** se tem o Figma MCP. Sem ele: implementar pela spec, marcar a verificação visual como "não verificada: sem acesso ao Figma" e avisar a coordenadora, para o usuário decidir (por exemplo, exportar os frames).

## 9. Fechamento da série

Só quando todas as specs das duas sessões estiverem em `completed/`:

1. **Integrar:** merge da branch do frontend na da série; conflitos de docs resolvidos preservando as duas partes.
2. **Suítes completas** dos dois lados, uma vez, na branch integrada.
3. **Revisão** do diff completo da série, no formato da skill `code-review` §3, antes do PR.
4. **Verificação ponta a ponta** (skill `verify`) pelos fluxos do roteiro, preferindo uma sessão dedicada, com contexto limpo. Falha de ambiente é "não verificado, com o motivo"; se bloquear um critério de aceite, pergunte.
5. **Banco de produção:** a suíte do backend contra o banco de produção, ou "não verificado". Migração nova vai junto; migração já aplicada nunca é editada (`AGENT.md` §6.3).
6. **Docs:** `SUMMARY.md` e `CHANGELOG.md` do módulo, aprendizados em `learn/`, linha do módulo no `AGENT.md` §1, `CODEMAP.md`, registro de revisões do design marcado como executado e `python3 .agent/tools/check_harness.py` sem achados.
7. **Entrega:** **um único PR** para a `develop`, só quando o usuário pedir; nunca `develop` → `main` no meio da série. Depois do PR, pergunte se acompanha (skill `pr-loop`).
8. **Resumo final** (`AGENT.md` §8): trilha, o que foi feito, o que foi verificado e como, o que ficou "não verificado" e por quê, pendências.

## 10. Checklist

- [ ] Opção de branches escolhida pelo usuário; modelo e esforço confirmados.
- [ ] Prompts do modelo preenchidos; tabela do gate vinda do roteiro.
- [ ] Backend sabe o id do frontend e o formato do aviso.
- [ ] Autorização antecipada escrita nos dois prompts, sem PR.
- [ ] Reforço de fidelidade ao Figma enviado; Figma MCP conferido.
- [ ] Acompanhamento sempre pelo `origin`.
- [ ] Fechamento na ordem da §9.
