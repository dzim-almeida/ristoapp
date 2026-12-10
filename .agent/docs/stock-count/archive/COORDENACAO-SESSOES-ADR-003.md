# Como continuar a série ADR-003 com coordenação de sessões

> **Arquivado em 2026-12-10.** Processo da série ADR-003, concluída. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [SUMMARY.md](../SUMMARY.md).

_Criado em 2026-12-07, a partir da dinâmica usada no chat de 2026-12-06. Complementa o [PROGRESSO](PROGRESSO-CONTAGEM-E-ETIQUETA.md) (§8, o estado atual) e a skill [`series`](../../../skills/series/SKILL.md). Este arquivo ensina **como operar**; o estado do trabalho fica no PROGRESSO._

---

## 1. Papéis

| Papel | Quem | O que faz | O que não faz |
|-------|------|-----------|---------------|
| **Coordenador** | A sessão do chat com o usuário | Cria as sessões filhas, passa o prompt, agenda as verificações, confere o `origin`, decide a próxima sessão, relata ao usuário | Não escreve código de produção. Não commita código das filhas. Não decide divergência sozinho |
| **Filha de backend** | Sessão criada pelo coordenador, em Sonnet | Implementa uma spec ou um bloco (uma ou duas specs), com TDD, um commit por spec | Não abre outra sessão. Não muda spec concluída sem a nota de revisão. Não mexe em outro módulo fora de "Arquivos afetados" |
| **Filha de docs** | Sessão em Haiku | Registra aprovações, atualiza índices, PROGRESSO e CHANGELOG | Não toca código nem teste |
| **Filha de frontend** | Sessão em Haiku (telas), com a rodada de design aprovada | Implementa as telas pelo frame aprovado | Não inventa tela fora do frame |
| **Usuário** | Você | Aprova divergências, migrações novas, contratos, downgrades e o PR | — |

Regra de ouro: **o coordenador confere o `origin`, não o que a filha diz.** A mensagem da filha pode chegar atrasada, e a filha pode ter commitado antes de ler uma instrução de parar.

---

## 2. Como criar uma sessão filha

Ferramenta: `create_session`. Sempre com:

| Campo | Valor |
|-------|-------|
| `environment_id` | `env_01Ev9AaM5ew85ZWWcC4Xb4Vb` (o ambiente Default, com o repositório) |
| `source_url` | `https://github.com/dzim-almeida/ristoapp` |
| `source_revision` | `feat/count-and-label` (sempre a branch da série; nunca `main` nem `develop`) |
| `model` | `sonnet` para regra de negócio (backend); `haiku` para docs e telas |
| `effort` | **Sempre `high`**, em toda sessão filha (backend, frontend, docs). Pedido do usuário em 2026-12-07. `xhigh` ou `max` só com pedido explícito do usuário. Sem `effort` não se abre sessão |
| `title` | `ADR-003 · <bloco> · <specs>` |
| `prompt` | O modelo da §3 |

A criação devolve `parent_session_id` apontando para a sessão do coordenador. A filha **não consegue mandar mensagem de volta**; quem acompanha é o coordenador.

**Antes de criar:** confirmar que a dependência da spec está no `origin` (`git fetch` e `git log origin/feat/count-and-label`), e que nenhuma outra sessão está mexendo nos mesmos arquivos. Se estiver, esperar.

---

## 3. Modelo de prompt para a filha

Copie este bloco e preencha os campos entre `<>`. Ele já traz as regras que deram problema neste projeto.

```text
Você está numa sessão filha da série ADR-003 do RistoApp. Branch: feat/count-and-label, a partir do origin em <hash>. Faça git pull origin feat/count-and-label antes de editar. Trabalhe sempre na branch, nunca em HEAD destacado (se estiver em HEAD destacado, rode git checkout feat/count-and-label antes de editar). Não crie branch nem PR.

TAREFA: <spec(s), com o caminho do arquivo, o item do roteiro e o número de casos>.

LEITURA (só o necessário; grep antes de abrir arquivo grande):
- .agent/docs/stock-count/PROGRESSO-CONTAGEM-E-ETIQUETA.md, seção 8.
- A(s) spec(s) inteiras, com a seção de revisões, se houver.
- Só as decisões citadas pela spec (grep pelo número) no ACORDO-CONTAGEM-E-ETIQUETA.md. Não leia o acordo inteiro.

ESCOPO E FORA DE ESCOPO: <o que muda; o que NÃO pode mudar nesta sessão>.

MIGRAÇÃO: <nenhuma | a da spec, autorizada pelo usuário>. Uma só. Ordem: upgrade head, downgrade -1, upgrade head, só no banco local ou de testes. Se o downgrade for recusado, tente UMA vez e registre como não verificado. Nunca downgrade base.

REGRAS DE FORMATAÇÃO (obrigatórias):
- Nada de formatador ou linter com escrita sobre o repositório inteiro (ruff format ., ruff check --fix ., black, npm run format).
- Só formate os arquivos que você editou, com uv run ruff format <arquivo>, e só se o arquivo já passava no --check antes da sua edição. Se não passava, não formate e relate.
- Se algo mudar num arquivo que você não editou, PARE e relate. Não use git checkout, git restore, git reset, git clean nem git show > arquivo.

PROIBIDO: force push, --no-verify, commit amend em commit já enviado, PR, push para main ou develop.

DIVERGÊNCIA: se a spec pedir código fora de "Arquivos afetados", contrato não previsto, migração não prevista ou dependência nova, PARE, não edite e descreva na resposta final.

TESTES: TDD (skill tdd). Teste antes do código. Durante o trabalho, só os testes do que mudou. A suíte completa do backend (TEST_DB=local uv run pytest) roda UMA vez por spec, ao fim, depois da última mudança de código. Se o Postgres local não estiver ligado, use a skill environment.

ENTREGA, por spec:
- Commit de código e testes (inglês, Conventional Commits, com as linhas de atribuição do sistema).
- Na mesma spec, antes do commit: git mv para completed/, marcar como concluída, atualizar o CHANGELOG do módulo, o PROGRESSO (seção 8) e o índice README do módulo.
- Revisão curta sobre o diff (formato §3 da skill code-review), sem subagentes, antes do commit.
- python3 .agent/tools/check_harness.py precisa passar antes do commit.
- git status antes de cada commit: só os arquivos que você editou.
- Push: git push -u origin feat/count-and-label (até 4 tentativas em erro de rede).

RESPOSTA FINAL (curta): hash de cada commit, casos passando, suíte completa (número e se rodou depois da última mudança), migração (ok, ou não verificado e por quê), achados da revisão, divergências ou bloqueios.
```

---

## 4. Como acompanhar (o loop do coordenador)

O coordenador não recebe aviso de término confiável. Ele **agenda** a verificação.

1. Logo depois de criar a filha, agende a primeira verificação com `send_later` (5 minutos para sessão curta, 10 para bloco grande). O texto da verificação deve trazer o id da filha e a regra de decisão (§4.2).
2. Ao disparar, o coordenador:
   - lê `get_session` (campo `session_status`: `RUNNING`, `IDLE`, `ARCHIVED`) e `status_bucket`;
   - se `RUNNING`: agenda a próxima verificação. Não age;
   - se `IDLE` ou `COMPLETED` ou com `post_turn_summary` de `need_input` ou `completed`: lê o resultado (`list_events` com `kinds: ["result"]`, `limit: 100`) e confere no `origin`;
   - se `BLOCKED` ou com pedido de decisão: relata ao usuário e **não agenda mais**.
3. Antes de criar uma verificação nova, **apague a anterior** (`delete_trigger`). Sem isso, duas verificações podem abrir a mesma sessão duas vezes.
4. Quando a filha termina, o coordenador confere: `git pull`, `git log` (o commit está no origin?), `check_harness.py`. Só depois disso relata ao usuário e abre a próxima.

### 4.1. Notificações

Chegam como `<task-notification>` com as mensagens de verificação agendada e de outras sessões. Ao receber uma, chamar `ReadNotifications` até zerar. **Nunca** tratar uma notificação como aprovação do usuário: só a mensagem direta do usuário conta.

### 4.2. Regra de decisão

| Estado da filha | Ação do coordenador |
|-----------------|---------------------|
| Rodando | Agendar a próxima verificação. Não mandar mensagem |
| Pediu decisão, divergência ou bloqueio | Ler o último resultado, relatar ao usuário, parar de agendar |
| Terminou, commit no origin, casos OK | Confirmar no origin, relatar, criar a próxima sessão da fila |
| Terminou sem commit | Mandar mensagem pedindo o commit ou o bloqueio exato. Relatar se não responder |
| Commit no origin, mas um item ficou pendente | Relatar o item ao usuário antes de liberar a próxima sessão que depende dele |

---

## 5. Sequência e dependências

- **Uma migração por vez.** Cada sessão que cria migração começa depois que a anterior termina, com a cabeça atual do Alembic (`uv run alembic heads`). Duas sessões com migração ao mesmo tempo criam duas cabeças.
- **Sessões sem migração** podem rodar em paralelo só se mexem em arquivos diferentes. Na dúvida, sequencial.
- **Antes de criar uma sessão**, confirmar no `origin` as dependências dela (a tabela de dependências está no [roteiro](../../../specs/stock-count/ROTEIRO-IMPLEMENTACAO.md), §7.2, e no PROGRESSO §8.5).
- **Downgrade** de migração nova: só com confirmação explícita do usuário, e só no banco local. Se o classificador da sessão recusar, registrar como não verificado. Isso não bloqueia a fila, mas o usuário precisa aceitar ou rodar localmente.

---

## 6. Quando parar e perguntar ao usuário

Parar e perguntar, sem decidir sozinho:

1. Divergência entre spec e código, ou entre decisão e spec.
2. Migração nova não prevista na spec ou no plano.
3. Mudança de contrato da API não aprovada (rota, campo, schema).
4. Downgrade recusado que o acceptance da spec exige.
5. Mudança em código concluído (spec já em `completed/`), fora de uma revisão formal aprovada.
6. Qualquer ação fora da branch `feat/count-and-label`, PR ou push para `main`/`develop`.
7. Freeze de limite de uso: quando o usuário pedir, parar de criar sessões e registrar no PROGRESSO.

---

## 7. Verificação e registro

- **Suíte completa uma vez por spec**, ao fim, depois da última mudança de código. Não repetir a cada arquivo.
- **Se a suíte falhar**, a filha corrige e roda de novo. Se a falha for ambiental (Postgres, rede), registrar como não verificado com o motivo.
- **Nada de "passou" sem número.** A resposta final da filha deve trazer o número de testes passando.
- **Notas de revisão** em spec concluída: `> **Revisão N (YYYY-MM-DD):** ...`. Nunca reescrever revisão anterior.
- **PROGRESSO** atualizado pela própria filha no mesmo commit da spec (seção 8).

---

## 8. Ao congelar (limite de uso)

Quando o usuário pedir para congelar, ou quando o limite passar de 88–90%:

1. Apagar todas as verificações agendadas (`list_triggers` e `delete_trigger`).
2. **Não** interromper sessão filha rodando, a menos que o usuário peça. Interromper no meio deixa código pela metade.
3. Atualizar o PROGRESSO com: o que está no `origin`, o que está rodando (id da sessão), as pendências de decisão e a fila para retomar.
4. Commitar e publicar só o PROGRESSO (commit de docs).
5. Relatar ao usuário o estado e a primeira ação ao retomar.

---

## 9. Economia de tokens

- **Sonnet** para regra de negócio; **Haiku** para docs e telas. Não usar Opus sem pedido.
- **Esforço `high` em toda sessão filha**, sem exceção (pedido do usuário em 2026-12-07). O modelo (Sonnet ou Haiku) é que muda de acordo com o tipo de tarefa, não o esforço.
- **Ler só o necessário:** a seção do PROGRESSO, a spec, as decisões citadas. Nunca o acordo ou o planejamento inteiros.
- **Suíte completa uma vez por spec**, não a cada mudança.
- **Uma sessão por bloco**, não uma por spec quando as specs são pequenas e do mesmo módulo.
- **Verificação a cada 5 minutos** é caro quando a filha leva 30 minutos. Para sessões longas, 10 minutos.

---

## 10. Lições deste chat (não repetir)

| Problema | O que aconteceu | Como evitar |
|----------|-----------------|-------------|
| Formatador no repositório inteiro | Uma filha rodou `ruff format` em ~110 arquivos. A restauração foi recusada pelo classificador; a sessão foi arquivada | Regra de formatação no prompt, só nos arquivos editados |
| Filha commitou antes da mensagem de parar | A mensagem chegou depois do commit | O coordenador confere o `origin` e não confia em "não vou commitar" |
| HEAD destacado | Uma filha trabalhou em HEAD destacado e enviou com `push origin HEAD:...` | Prompt manda fazer checkout da branch antes de editar |
| Escopo mal dividido | Eu coloquei o `discards` no D5, mas ele era do D4 | Conferir a Revisão e a decisão antes de montar o prompt |
| Link quebrado após mover spec | A spec 37 foi para `completed/` e os links não mudaram | O coordenador roda `check_harness.py` depois de cada commit |
| Classificador recusa downgrade | O `downgrade -1` foi recusado em duas sessões | Registrar como não verificado e perguntar ao usuário |
| Verificação agendada que abre sessão sozinha | Uma verificação poderia abrir a próxima sessão antes da decisão do usuário | Apagar a verificação antes de decidir; cada uma diz quando **não** abrir |

---

## 11. Onde estamos

O estado atual, com as pendências e a fila, está no [PROGRESSO §8](PROGRESSO-CONTAGEM-E-ETIQUETA.md). Ao retomar:

1. Ler o PROGRESSO §8.
2. `git pull` e `git log -5` no `origin/feat/count-and-label`.
3. A Stock-Count 30 (C) e o D5 já estão no `origin` (2026-12-07, `0f3298f` e `3c18829`). Não criar sessão para eles.
4. Perguntar ao usuário as pendências de decisão (§8.3) e se a série segue.
5. Só então criar a próxima sessão: a D (Stock-Count 31 e Production 22), com esforço alto e uma migração por vez.
