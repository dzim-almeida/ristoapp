# Sandbox do terminal do agente esconde o Docker e o Postgres local

- **Data:** 2026-10-07
- **Módulo:** _shared
- **Spec relacionada:** planejamento do `inventory` (testes descartáveis das Inventory 01 e 02)
- **Tipo:** ambiente

## Contexto
Para conferir triggers e o `pg_trgm` no Postgres local, `docker info` e `docker compose` respondiam "failed to connect to the docker API ... The system cannot find the file specified", e o `Get-Process` nem listava o Docker Desktop, que estava aberto.

## Aprendizado
Os comandos do terminal do agente rodam num sandbox que não enxerga o *named pipe* do Docker Desktop (`//./pipe/dockerDesktopLinuxEngine`) nem os processos dele. O mesmo comando fora do sandbox funciona, assim como os scripts que conectam no Postgres em `localhost:5432`.

## Como aplicar
Antes de concluir que o Docker está desligado, repita `docker info` fora do sandbox. Só peça ao usuário para abrir o Docker Desktop se falhar também fora dele. Comandos `docker compose ...` e scripts contra o banco local rodam fora do sandbox.

Se falhar também fora do sandbox, o Docker Desktop está fechado: `Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"` (fora do sandbox) o abre, e o daemon responde em cerca de um minuto (2026-10-26, verificação final do `tech-spec`).
