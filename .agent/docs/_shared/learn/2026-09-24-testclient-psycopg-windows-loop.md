# Testes com psycopg async no Windows precisam de `SelectorEventLoop`

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-01 (auth), caso 13
- **Tipo:** ambiente

## Contexto
Na rodada 2 do eval 05, o teste do `/health` rodou no Windows, fora do Docker. O `TestClient` sobe o app num loop asyncio próprio, e no Windows esse loop é o `ProactorEventLoop`. O psycopg3 async não funciona nele. A necessidade do ajuste foi confirmada: sem ele, o teste falha com `psycopg.InterfaceError: Psycopg cannot use the 'ProactorEventLoop'`.

## Aprendizado
O `TestClient` aceita `backend_options`, que ele repassa ao anyio. Passar `{"loop_factory": asyncio.SelectorEventLoop}` resolve o problema sem mexer na event loop policy, que está deprecada no Python 3.14.

## Como aplicar
- Testes que acessam o banco pelo `TestClient`: usar `TestClient(app, backend_options=BACKEND_OPTIONS)`, com `BACKEND_OPTIONS = {"loop_factory": asyncio.SelectorEventLoop} if sys.platform == "win32" else {}`.
- Testes com `httpx.AsyncClient` + `@pytest.mark.anyio`: a fixture `anyio_backend` deve devolver `("asyncio", {"loop_factory": asyncio.SelectorEventLoop})` no Windows. O `anyio_backend` atual de `backend/tests/conftest.py` só devolve `"asyncio"` e precisa desse ajuste quando o primeiro teste async com banco entrar.
