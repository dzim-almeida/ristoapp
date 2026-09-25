# `src` precisa de `__init__.py` para os imports `from src...` funcionarem no `fastapi dev`

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** CORE-01 (Revisão 1)
- **Tipo:** armadilha

## Contexto
Com `src/` sem `__init__.py`, o `fastapi dev ./src/main.py` põe `src/` no `sys.path` e importa `main`. Qualquer `from src.core...` quebrava com `No module named 'src'`, enquanto o pytest (`pythonpath = ["."]`) só enxerga `src.core...`.

## Aprendizado
Com `src/__init__.py`, o CLI sobe até `backend/`, põe esse diretório no path e importa `src.main:app`. Assim o mesmo import funciona no app, no pytest e no Alembic. Misturar `core...` com `src.core...` carrega o módulo duas vezes: são dois `AppError` diferentes, e o handler deixa de capturar o erro (vira 500).

## Como aplicar
- Sempre `from src...`. Não apagar `src/__init__.py`.
- Os nomes dos loggers seguem o `__name__` (`src.core.errors`). Logger novo em `core/logging.py` usa o prefixo `src.`.
