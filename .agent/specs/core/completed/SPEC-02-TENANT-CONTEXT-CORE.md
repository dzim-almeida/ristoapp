# CORE-02 — Contexto de tenant e configuração do Modo Operacional

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Backend (FastAPI, `core` e infraestrutura) |
| Dependências | CORE-01 |
| Bloqueia     | Operational 01, Inventory 22, Tech-spec 15, Production 17 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 4, 29, 38 e F11; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - O campo do `Settings` segue a convenção dos outros (`OPERATIONAL_PAIRING_SECRET`, `SecretStr`). `operational_pairing_secret` é a propriedade que devolve a chave em bytes. Em `development` e `test`, sem a variável, ela usa uma chave local fixa (a spec só proíbe a ausência fora desses ambientes).
> - A checagem do segredo roda depois das checagens de produção que já existiam, para as mensagens de erro atuais não mudarem.
> - Fora da lista: `tests/core/test_app.py` e `tests/scripts/test_seed.py` (corrigido depois, na suíte completa da série), cujo fixture `production_app` ganhou o segredo (sem ele o app de produção não sobe mais, como pede o critério 2); `DOCKER_SETUP.md`, com a nota do proxy.
> - O critério do IP real é verificado com o `ProxyHeadersMiddleware` do Uvicorn com `trusted_hosts="*"` (o que `--forwarded-allow-ips='*'` liga) e com a presença das opções no `Dockerfile` e no compose.

> **Revisão 2 (2026-12-12) — e-mail em produção (CORE-03):** a checagem de produção do `Settings` passou a exigir também `EMAIL_BACKEND=resend`, `RESEND_API_KEY` e um `EMAIL_FROM` fora de `.invalid`. O `build(ENVIRONMENT="production", ...)` do caso 3 e a fixture `production_app` de `tests/core/test_app.py` ganharam as variáveis de e-mail.

## 1. Objetivo

Dar ao backend três peças transversais de que o Modo Operacional precisa:
- o contrato mínimo de leitura `TenantContext`, para os serviços lerem sem usuário;
- as configurações do pareamento e do cookie do dispositivo;
- o IP real do cliente atrás do proxy do Render.

## 2. Escopo

**Dentro do escopo**
- `Protocol` `TenantContext` em `core/context.py`.
- `Settings`: `operational_pairing_secret` e `operational_cookie_params`.
- Uvicorn com cabeçalhos de proxy no `Dockerfile`.

**Fora do escopo**
- Uso do `TenantContext` nos módulos: Inventory 22, Tech-spec 15 e Production 17.
- Qualquer mudança no `SecurityContext` do `auth` (decisão 29).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/context.py` | criar | `TenantContext` |
| `backend/src/core/config.py` | alterar | `operational_pairing_secret` (obrigatório fora de `development`/`test`) e `operational_cookie_params` |
| `backend/.env.example` | alterar | `OPERATIONAL_PAIRING_SECRET` com valor de exemplo |
| `backend/Dockerfile` | alterar | `--proxy-headers --forwarded-allow-ips='*'` no comando do Uvicorn |
| `docker-compose.yml` | alterar | Mesmo par de opções no `fastapi dev`, se aceitar; senão registrar que o local não precisa |
| `backend/tests/core/test_tenant_context.py` | criar | Testes desta spec |

## 4. Contrato

```python
class TenantContext(Protocol):
    @property
    def company_id(self) -> uuid.UUID: ...
    @property
    def role(self) -> str: ...
```

`role` é tipado como `str` porque o `core` não importa de `modules/` e `CompanyRole` vive no `auth`. `CompanyRole` é um `StrEnum`, então `SecurityContext` satisfaz o `Protocol` sem mudar.

`operational_cookie_params`: mesmo `secure`, `samesite` e `domain` de `refresh_cookie_params`, com `key = "ristoapp_device"`, `path = "/api/v1/operational"` e `httponly = True`.

## 6. Especificação técnica

- `operational_pairing_secret`: `SecretStr`, no mínimo 32 caracteres. A validação recusa a ausência fora de `development` e `test`, com mensagem em inglês, como os outros segredos do `Settings`.
- O segredo nunca aparece em log nem em `repr`.
- No Render, o serviço só é alcançado pelo proxy, então `--forwarded-allow-ips='*'` não abre falsificação de IP. Registrar isso no `DOCKER_SETUP.md`.

## 7. Decisões desta spec

1. `role: str` no `Protocol` (motivo: o `core` não importa de `modules/`; o `StrEnum` atende).
2. Segredo próprio para o HMAC do pareamento, e não o do JWT (motivo: rotação independente).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] `SecurityContext` passa na checagem de tipo onde se espera `TenantContext` (`mypy` ou teste com `isinstance` de `runtime_checkable`).
- [x] Sem `OPERATIONAL_PAIRING_SECRET` fora de `development`/`test`, o `Settings` falha ao subir.
- [x] `operational_cookie_params` herda `secure`, `samesite` e `domain` do refresh.
- [x] Atrás de um proxy com `X-Forwarded-For`, `request.client.host` é o IP do cliente.

## 10. Casos de teste

Arquivo `backend/tests/core/test_tenant_context.py`:

1. `SecurityContext` é aceito como `TenantContext`.
2. Uma dataclass com `company_id` e `role` é aceita como `TenantContext`.
3. `Settings` sem o segredo em `production` levanta erro de validação.
4. Segredo curto é recusado.
5. `operational_cookie_params` traz a chave, o caminho e o `httponly` próprios.
