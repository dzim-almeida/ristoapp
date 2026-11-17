# O `git mv` que ativa a spec fica no índice e entra no próximo commit

- **Data:** 2026-11-13
- **Módulo:** _shared
- **Spec relacionada:** série do `operational` (Inventory 22, CORE-02)
- **Tipo:** ambiente do agente

## Contexto
Numa série com um commit por spec, a spec seguinte foi ativada (`git mv ... specs/active/`) antes de um ajuste no commit anterior. O `git commit --amend` e um commit de correção com `git add` de arquivos específicos levaram junto a movimentação da spec recém-ativada.

## Aprendizado
`git mv` grava a renomeação direto no índice. Qualquer `git commit` (com ou sem `--amend`) commita o índice inteiro, não só os arquivos passados ao `git add`.

## Como aplicar
- Antes de um commit que não é o da spec ativa, confira `git diff --cached --stat`.
- Para commitar só alguns arquivos com outra coisa no índice: `git commit <arquivos> -m ...` (commita só os caminhos dados) ou ative a spec depois do commit de correção.
- Se já entrou: tire a renomeação do commit com `git rm --cached <novo caminho>` e `git update-index --add --cacheinfo 100644,<blob>,<caminho antigo>`, e `git commit --amend --no-edit` (só em commit não enviado).
