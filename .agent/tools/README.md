# `tools/` — Ferramentas do Harness

Scripts que **verificam** o Harness e os READMEs de código. Não fazem parte da aplicação nem dos testes dela. Só biblioteca padrão do Python (3.11+), sem `uv sync`.

## Arquivos

| Arquivo | O que faz |
|---------|-----------|
| [`check_harness.py`](./check_harness.py) | Validador estrutural do Harness (`.agent/`) e dos READMEs de código |
| [`rotate_changelogs.py`](./rotate_changelogs.py) | Move as entradas antigas de um `CHANGELOG.md` acima do limite para `archive/CHANGELOG.md` (mantém as 10 mais novas, refaz os links relativos, sem perder entrada). `--dry-run` mostra o que moveria |
| [`tests/`](./tests/) | Testes do validador (incluindo as checagens que precisam ficar verdes no repositório real) e do `rotate_changelogs.py` |

## Como rodar

Da raiz do repositório:

```bash
python3 .agent/tools/check_harness.py
```

Para uma checagem só (repetível): `--check links`. Código de saída: `0` limpo, `1` com achados, `2` uso errado.

Os testes do validador:

```bash
cd backend && uv run pytest ../.agent/tools/tests
```

## Checagens

| `--check` | Falha quando |
|-----------|--------------|
| `links` | Um link Markdown relativo (no `.agent/`, no `CLAUDE.md`, no `README.md` da raiz e nos READMEs de código) aponta para arquivo que não existe. Ignora URLs, âncoras, `{{...}}` de template e código |
| `active` | Há mais de uma spec em `specs/active/` |
| `indexes` | Um arquivo de `rules/`, `skills/`, `learn/` ou `specs/{module}/` (inclusive `completed/`) não é citado no `README.md` que indexa a pasta |
| `modules` | Uma linha da tabela de módulos do `AGENT.md` aponta para uma pasta de `docs/` ou `specs/` que não existe |
| `docs` | Um módulo de `docs/` não tem `README.md` na raiz dele (`_shared` fica de fora). O README de um submódulo não basta |
| `environment` | Um aprendizado `Tipo: ambiente` de `docs/_shared/learn/` não está linkado na skill [`environment`](../skills/environment/SKILL.md) |
| `codemap` | O [`CODEMAP.md`](../CODEMAP.md) cita (entre crases, com `backend/`, `frontend/` ou `.agent/`) um caminho que não existe, ou deixa sem linha uma pasta de código, um `docs/{module}/` ou um `specs/{module}/` |
| `specs` | O `Status` do cabeçalho de uma spec ou a coluna `Situação` do índice do módulo contradiz a pasta onde a spec está (`completed/` = Concluída; fora dela, não) |
| `changelogs` | Um `docs/{module}/CHANGELOG.md` passa de 200 linhas. Rode `rotate_changelogs.py` |
| `learnings` | Um aprendizado de `docs/**/learn/` foge da regra `session-learnings` §3 (título, campos `Data`/`Módulo`/`Tipo`, as três seções, `Tipo` fora de `armadilha`, `decisão`, `padrão validado` ou `ambiente`, `Data` diferente da do nome do arquivo, `Módulo` diferente da pasta, mais de 25 linhas), ou dois aprendizados da mesma pasta repetem um termo entre crases no título (provável duplicado: funda-os) |
| `code-readmes` | Uma pasta de código não tem `README.md`, falta uma seção obrigatória, o `## Arquivos` não cita uma entrada da pasta, ou cita uma que não existe mais |

## READMEs de código

Cada pasta importante de código tem um `README.md` que diz o que há nela, para o agente achar o arquivo certo sem varrer a pasta. A lista de pastas cobertas é `CODE_DIRS` em `check_harness.py`: `backend/src/core`, `backend/src/modules/*`, `frontend/src/features/*` e `frontend/src/shared/{api,components,composables,layout,utils}`.

Seções obrigatórias, nesta ordem: `## Propósito`, `## Arquivos`, `## Dependências`, `## Testes`, `## Docs e specs`.

Regras:

- **`## Arquivos` cita cada entrada do primeiro nível da pasta** (arquivo ou subpasta), entre crases, na primeira coluna da tabela. Fica de fora só o que o validador ignora: testes (`test_*.py`, `*.test.ts`), stories (`*.stories.ts`), `__init__.py`, `__pycache__` e o próprio `README.md`.
- **Só o primeiro nível.** O conteúdo de subpastas (`services/`, `components/`) é resumido na linha da subpasta, sem listar cada arquivo. Assim o README não envelhece a cada arquivo novo.
- **Uma linha pode agrupar entradas** (`` `BaseA`, `BaseB/` ``), útil em `shared/components`.
- **Mantenha curto** (até ~60 linhas) e **sem repetir** o que já está na spec ou no `SUMMARY.md`: o README diz *onde está o quê*, não *como funciona*.
- **Criou, renomeou ou apagou um arquivo ou subpasta do primeiro nível?** Atualize a tabela na mesma tarefa. O validador falha se esquecer.
- **Pasta nova de código** (módulo do backend, feature do frontend): crie o `README.md` com as cinco seções. O padrão `modules/*` e `features/*` já a cobre sozinho.

## Pre-commit

O hook [`.githooks/pre-commit`](../../.githooks/pre-commit) roda o validador completo a cada `git commit` (menos de um segundo) e **bloqueia** o commit se houver achados. Sem Python 3.11+ no PATH ele avisa e deixa passar.

Ative uma vez por clone (o Git não versiona a configuração de hooks):

```bash
git config core.hooksPath .githooks
```

Não use `--no-verify` para contornar: o `AGENT.md` §6.3 proíbe, e o achado volta no próximo commit. Corrija o que o validador apontou.

## Estado conhecido

Em 2026-11-17, o validador completo roda limpo e **todas** as checagens estão nos testes do repositório real (`test_the_real_repository_is_clean`). Um achado novo em qualquer uma delas falha a suíte do validador. Falta só ligar o validador completo ao pre-commit.
