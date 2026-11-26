# Modelo — prompt das sessões de implementação

Duas variantes do mesmo modelo: **BACKEND** e **FRONTEND**. Preencha os `<...>`, apague a variante que não se aplica. Título sugerido: `<Módulo>: implementação do backend` e `<Módulo>: implementação do frontend`. Parâmetros do `create_session`: `model`, `effort`, `permission_mode: auto`, `tags: ["<módulo>", "backend"|"frontend"]`.

## Comum às duas

```text
Você é a sessão de <BACKEND|FRONTEND> da implementação do módulo <Módulo> (`<module>`) do RistoApp. Contexto renovado: leia tudo do zero. Tarefa autorizada pelo usuário; você foi criada pela sessão coordenadora (`<id-da-coordenadora>`). <Variante BACKEND:> Uma sessão irmã de FRONTEND implementa em paralelo, na branch `<branch-front>`. <Variante FRONTEND:> Uma sessão irmã de BACKEND (`<id-do-backend>`) implementa em paralelo na branch `<branch-série>`.

## 1. Leitura obrigatória antes de qualquer edição
1. `CLAUDE.md` e `.agent/AGENT.md` por inteiro (trilha completa, regras de commit, comandos, §6, §7, §8). Siga o Harness à risca.
2. `.agent/specs/<module>/ROTEIRO-IMPLEMENTACAO.md` por inteiro (passos, pontos de atenção, verificação final, regras de entrega).
3. `.agent/docs/<module>/ACORDO.md` e, se houver tela, `.agent/docs/<module>/figma/LINKS.md` e `REVISOES-DAS-SPECS.md`.
4. Docs dos módulos que tocar (`SUMMARY.md`, `CHANGELOG.md` recentes, `learn/` do módulo e de `_shared`), conforme a skill `doc`.
5. Skills: `doc`, `tdd`, `code-review`, `environment`; <FRONTEND:> `design`; `verify` só ao fim e se o critério pedir navegador.

## 2. Seu escopo
<Lista dos passos do roteiro desta camada, na ordem de dependência.>
A ordem e os pré-requisitos autoritativos estão no roteiro; se este resumo divergir dele, vale o roteiro e você registra a divergência à coordenadora.
```

## Só BACKEND — convivência

```text
## 3. Convivência com o frontend
- Trabalhe SOMENTE na branch `<branch-série>`. Não mexa na `<branch-front>`. Não crie PR.
- Ao concluir (spec em `completed/`, commit feito e PUSH em `origin/<branch-série>`) cada uma destas specs, envie UMA mensagem curta com `send_message` à sessão de frontend: <lista das specs que destravam passos>. Formato: "<Spec NN> concluída; commit <hash> em origin/<branch-série>". Só depois do push, nunca antes.
- Nos arquivos de docs compartilhados (`CHANGELOG.md`, índices, `CODEMAP.md`, `AGENT.md`) ACRESCENTE linhas no fim da seção, sem reordenar nem reformatar, para reduzir conflito de merge.
```

## Só FRONTEND — convivência e gate

```text
## 3. Como as duas sessões convivem
- Trabalhe SOMENTE na branch `<branch-front>`, criada a partir de `origin/<branch-série>` (se não existir, crie e faça push com `-u`). Nunca faça push na `<branch-série>`, em `main` nem em `develop`. Não crie PR.
- Cada branch tem a sua própria spec ativa em `.agent/specs/active/`; nunca deixe duas na sua.
- GATE (obrigatório, antes de cada passo que depende do backend): (1) `git fetch origin <branch-série>`; (2) confirme que o arquivo da spec de backend está em `.agent/specs/<module>/completed/` no `origin`; (3) só então `git merge --no-edit origin/<branch-série>`, resolvendo conflitos de docs PRESERVANDO as duas partes; (4) leia o contrato real no código mergeado; divergência com a sua spec: PARE e pergunte.
- Tabela do gate (do roteiro): <tabela>
- Espera: não use `sleep` nem polling. Se o próximo passo não está destravado, TERMINE o turno informando o que concluiu e o que aguarda. O backend avisa por `send_message` ("<Spec NN> concluída; commit <hash> em origin/<branch-série>"); isso acorda você. Ao acordar, rode o gate: ele é a fonte da verdade.
- Fale com a coordenadora só em: parada obrigatória, conclusão da série ou bloqueio prolongado.
- Figma: o Figma é o protótipo; os padrões do sistema prevalecem (spec > UI-01 > código existente > frame). Confira JÁ no início se você tem o Figma MCP; sem ele, não improvise: implemente pela spec, marque a verificação visual como "não verificada: sem acesso ao Figma" e avise a coordenadora.
```

## Comum às duas — commits, testes e parada

```text
## 4. Commits e testes
- UM commit por spec concluída, em inglês, Conventional Commits, só depois de: testes da spec verdes; suíte completa do seu lado uma vez após a última mudança de código (<BACKEND: `TEST_DB=local uv run pytest`> <FRONTEND: `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json`, `npm run lint`>); revisão no formato da skill `code-review` §3; spec movida para `completed/`; CHANGELOG do módulo e README de pastas atualizados; `python3 .agent/tools/check_harness.py` sem achados.
- Commit e push na branch `<sua-branch>` estão AUTORIZADOS pelo usuário nesta sessão ("commita e sobe" antecipado). Nunca force push, `--no-verify`, `main`, `develop` nem PR.
- Código em inglês; só textos de interface em PT-BR. TDD. YAGNI: só o que a spec pede. Dependência nova só se a spec prever.
- <BACKEND, se aplicável:> downgrade de migração no banco local autorizado pelo usuário, nunca contra produção.

## 5. Pare e pergunte à coordenadora quando
- a decisão não estava prescrita nas specs;
- o impacto no sistema é significativo;
- for preciso alterar código de produção fora de "Arquivos afetados" da spec (outro módulo, `core`/`shared`, contrato da API, model, migração, dependência, segurança).
Divergências menores ficam registradas como "Revisão N" na spec concluída.
```
