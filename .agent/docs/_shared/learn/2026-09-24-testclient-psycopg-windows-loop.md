# Testes com psycopg async no Windows precisam de `SelectorEventLoop`

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-01 (auth), caso 13
- **Tipo:** ambiente

## Contexto
Na rodada 2 do eval 05, o teste do `/health` rodou no Windows, fora do Docker. O `TestClient` sobe o app num loop asyncio próprio, e no Windows esse loop é o `ProactorEventLoop`. O psycopg3 async não funciona nele. A necessidade do ajuste foi confirmada: sem ele, o teste falha com `psycopg.InterfaceError: Psycopg cannot use the 'ProactorEventLoop'`.

## Aprendizado
O `TestClient` aceita `backend_options`, que ele repassa ao anyio. Passar `{"loop_factory": asyncio.SelectorEventLoop}` resolve o problema sem mexer na event loop policy, que está deprecada no Python 3.14. O mesmo vale para a fixture `anyio_backend` do pytest. Isso foi conferido: com `("asyncio", {"loop_factory": asyncio.SelectorEventLoop})`, o teste roda fora do `ProactorEventLoop`; com só `"asyncio"`, roda nele.

## Como aplicar
- **Padrão do projeto** (`httpx.AsyncClient` + `@pytest.mark.anyio`): a fixture `anyio_backend` de `backend/tests/conftest.py` devolve `("asyncio", {"loop_factory": asyncio.SelectorEventLoop})` quando `sys.platform == "win32"`, e `"asyncio"` nos outros sistemas. Esse ajuste está previsto na Spec 01 §9.
- Se, excepcionalmente, algum teste usar o `TestClient`, o equivalente é `TestClient(app, backend_options={"loop_factory": asyncio.SelectorEventLoop})` no Windows. Evite: o `TestClient` roda o app em outro loop, e as sessões async das fixtures não podem ser compartilhadas entre loops.
