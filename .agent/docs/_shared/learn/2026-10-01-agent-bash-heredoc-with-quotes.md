# Ferramenta Bash do agente: heredoc longo com aspas simples quebra; use um arquivo de script

- **Data:** 2026-10-01
- **Módulo:** _shared
- **Spec relacionada:** Auth 13 e Auth 14 (implementação)
- **Tipo:** ambiente

## Contexto
Scripts Python de edição passados por `python - <<'PYEOF' ... PYEOF` na ferramenta Bash (Git Bash, Windows) falharam duas vezes com `unexpected EOF while looking for matching '`, sem executar nada.

## Aprendizado
Mesmo com o delimitador entre aspas, a ferramenta quebra quando o corpo é longo e tem apóstrofos ou aspas triplas (`caller's`, `'''`). Heredocs curtos funcionam; não dá para saber de antemão onde está o limite.

## Como aplicar
Para scripts de edição com mais de algumas linhas, grave o script com a ferramenta de escrita no scratchpad da sessão e rode `uv run --project backend python <arquivo>`. Para mudanças pontuais, use a ferramenta de edição.
