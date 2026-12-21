# Sessão na nuvem sem Python 3.14 e com o download do `uv` recusado: o backend não sobe

- **Data:** 2026-12-12
- **Módulo:** _shared
- **Spec relacionada:** Inventory 48 (verificação)
- **Tipo:** ambiente

## Contexto
`uv sync` no backend falhou: o projeto exige Python 3.14 e a imagem da nuvem só tem 3.11 a 3.13. O download do 3.14 pelo `uv` passa por `releases.astral.sh` e pelo GitHub e foi recusado pelo proxy (504).

## Aprendizado
Nesta sessão (2026-12-12) a imagem não tinha o 3.14 e o proxy recusou o download, então o backend e o `pytest` não rodaram. Pode ser passageiro (os passos do `environment` supõem que funciona): confira com `uv python find 3.14` e tente o `uv sync` uma vez; se o mesmo erro voltar, não repita.

## Como aplicar
Registre a verificação ponta a ponta como "não verificado", com este motivo. No frontend, verifique no Chromium com a API simulada por `page.route` (login pelo `POST /auth/refresh` mockado, envelope `{success, data, meta}`), com `VITE_API_BASE_URL` apontando para um host que o mock intercepta.

> **Atualização (2026-12-19):** numa sessão nova o `uv sync` baixou o Python 3.14 sem erro e a suíte rodou (`TEST_DB=local`, Postgres 16 do sistema). Tente o `uv sync` uma vez antes de registrar "não verificado".
