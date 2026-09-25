# Imagem do backend: código dentro da imagem, sem root e `UV_NO_SYNC`

- **Data:** 2026-09-25
- **Módulo:** _shared
- **Spec relacionada:** deploy (Spec 01 §7, opção C)
- **Tipo:** armadilha

## Contexto
O primeiro deploy no Render falhou com `Path does not exist src/main.py`: o Dockerfile era só de desenvolvimento e o código chegava pelos volumes do compose, que o Render não usa.

## Aprendizado
- A imagem agora copia `src/`, `alembic/`, `scripts/` e `alembic.ini`, roda como o usuário `app` e o `CMD` aplica as migrações antes de servir na `$PORT`. O compose continua montando os volumes e trocando o comando por `fastapi dev`.
- Sem root, `uv run` falha com `Permission denied` em `/opt/venv`: por padrão ele sincroniza e tenta instalar as dependências de dev (pytest). `UV_NO_SYNC=1` na imagem resolve.
- O `.dockerignore` precisa excluir `.env.*`: existem `.env.dev` e `.env.test` na pasta, e o `COPY` os levaria para dentro da imagem.

## Como aplicar
Para testar como o Render: `docker build` e `docker run` **sem volumes**, com `ENVIRONMENT=production` e `PORT` diferente de 8000, e conferir `/health`. Testes do backend rodam no host (`uv run pytest`), não no container.
