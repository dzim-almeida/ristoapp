# CORE-05 — Rota `/ping` (API viva, sem banco)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-29) — revisão 1 |
| Camada       | Backend (FastAPI, `core`) |
| Dependências | CORE-01, Auth 01 (`/health`) |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-29): manter a API acordada no plano grátis do Render, com o banco no Neon |

> **Revisão 1 (2026-12-29) — o `/ping` não substitui o `/health` (decisão do usuário):** a versão aprovada também trocava o Health Check Path do Render para `/ping`. O usuário retirou essa parte: o `/health` continua como está, inclusive como Health Check Path (Auth 01 §6.3), e o `/ping` é uma rota a mais, só para o agendador. Mudaram §1, §2, §3, §6, §7 (D3 riscada), §8 e §9. A rota e os casos de teste não mudaram.

## 1. Objetivo

Criar uma rota pública que responde "a API está no ar" **sem consultar o banco**, para o **agendador externo** que evita que o serviço grátis do Render durma.

Ela é uma rota **a mais**: não substitui o `/health`, que continua conferindo o banco e segue como Health Check Path do Render.

### 1.1. Fatos que moldaram a spec

| # | Fato | Fonte |
|---|------|-------|
| F1 | O `/health` executa `SELECT 1` a cada chamada | `backend/src/core/health.py` |
| F2 | O Render grátis dorme após 15 minutos sem tráfego de entrada e leva cerca de 1 minuto para acordar | [Render, Free](https://render.com/docs/free) |
| F3 | O Render chama o Health Check Path a cada poucos segundos; aceita `2xx` e `3xx`. Após 60 segundos de falhas seguidas, reinicia a instância | [Render, Health Checks](https://render.com/docs/health-checks) |
| F4 | O Neon grátis suspende o banco após 5 minutos sem uso e dá 100 CU-horas por mês por projeto. Se acabarem, o banco para até o mês seguinte | [Neon, Pricing](https://neon.com/pricing) |
| F5 | O cron-job.org é grátis, aceita intervalos a partir de 1 minuto e desativa o job após mais de 25 falhas seguidas | [cron-job.org, FAQ](https://cron-job.org/en/faq/) |
| F6 | O proxy da Vercel só repassa `/api/*`. Qualquer outro caminho devolve o `index.html` com `200` | `frontend/vercel.json` |

**Consequência conhecida de F1, F3 e F4:** com o `/health` no Health Check Path, o Render consulta o banco a cada poucos segundos enquanto a API estiver acordada. Com a API acordada o mês inteiro, o Neon não dorme: no compute mínimo (0,25 CU), são cerca de 182 CU-horas por mês, acima das 100 do plano grátis. O `/ping` evita somar o agendador a esse consumo, mas não o reduz. O uso deve ser acompanhado no painel do Neon (§6.3).

## 2. Escopo

**Dentro do escopo**
- `GET /ping` em `core/health.py`.
- Testes da rota.
- Regras e docs que citam o `/health` como única rota fora de `/api/v1`.
- Instruções de configuração do agendador, em `@/docs/core/README.md`.

**Fora do escopo**
- Mudar ou substituir o `/health`: a rota e o uso dela como Health Check Path do Render continuam iguais (Revisão 1).
- Criar o job no cron-job.org: é conta do usuário, que faz o passo (§6.3).
- Troca de hospedagem, envio de e-mail fora do `BackgroundTasks` e migrações fora do início do contêiner (assuntos do Cloud Run, sem spec).
- Limite de requisições por IP na rota (D5).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/health.py` | alterar | Rota `GET /ping` |
| `backend/tests/core/test_app.py` | alterar | Casos 1 a 4 (§10) |
| `backend/src/core/README.md` | alterar | Linha do `health.py`: `GET /health` (com banco) e `GET /ping` (sem banco); intervalo das specs (CORE-01 a CORE-05) |
| `.agent/rules/api-contract.md` | alterar | §1.1: `/health` e `/ping` são as únicas rotas fora de `/api/v1` |
| `.agent/rules/backend-architecture.md` | alterar | Comentário do `health.py` na árvore de pastas |
| `.agent/docs/core/README.md` | alterar | `/ping` fora do envelope; seção "Manter a API acordada" (§6.3) |

`backend/src/main.py` **não muda**: o `health_router` já está registrado. Também não há migração, dependência nem variável de ambiente nova. Nenhum teste existente quebra.

## 4. Contrato da API

| Rota | Autenticação | Sucesso | Corpo |
|------|--------------|---------|-------|
| `GET /ping` | Nenhuma | `200` | `{"status": "ok"}`, fora do envelope, como o `/health` |

- Outro método devolve `405`, com o envelope de erro do CORE-01.
- `HEAD` também devolve `405` (D4).
- A rota não recebe parâmetros e não expõe versão, ambiente nem estado do banco.

| Pergunta | Rota |
|----------|------|
| O processo da API está respondendo? | `/ping` |
| A API consegue falar com o banco? | `/health` |

## 5. Schemas

Nenhum.

## 6. Especificação técnica

### 6.1. `backend/src/core/health.py`

```python
@router.get("/ping")
async def ping() -> dict[str, str]:
    """Liveness only, for the keep-awake scheduler (CORE-05). Never touches the database, so the
    scheduler does not wake Neon. It does not replace /health, which checks the database."""
    return {"status": "ok"}
```

A função não declara `Depends`. Nenhum middleware atual consulta o banco.

### 6.2. Regra `api-contract.md` §1.1

Trocar "`/health` é a única rota fora de `/api/v1` (infraestrutura)" por: "`/health` (com banco) e `/ping` (sem banco, CORE-05) são as únicas rotas fora de `/api/v1` (infraestrutura)".

### 6.3. Seção "Manter a API acordada" em `@/docs/core/README.md`

Conteúdo, nesta ordem:

1. **cron-job.org:** job `GET https://<serviço>.onrender.com/ping`, a cada 10 minutos, com aviso por e-mail em caso de falha.
2. **Usar o endereço do Render, nunca o da Vercel:** pela Vercel, `/ping` devolve o `index.html` com `200` (F6). O agendador mostraria sucesso com a API dormindo.
3. **O Health Check Path do Render continua `/health`.** O `/ping` não o substitui.
4. **Acompanhar as CU-horas no painel do Neon:** com a API acordada o mês inteiro, a checagem do Render mantém o banco ativo (§1.1).
5. **Limites:** as 750 horas grátis do Render cobrem um só serviço ligado o mês inteiro. O Render ainda pode reiniciar o serviço a qualquer momento e desaconselha o plano grátis em produção (F2).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rota nova, ao lado do `/health` | O `/health` com banco é a checagem do Render e serve para diagnóstico; a skill `verify` e os testes da Auth 01 dependem dele |
| D2 | Caminho `/ping`, na raiz | É infraestrutura, como o `/health`, e fica fora do proxy da Vercel. Exige ajustar a regra `api-contract` §1.1 |
| ~~D3~~ | ~~O Health Check Path do Render passa a ser `/ping`~~ | Retirada na Revisão 1: o `/ping` não substitui o `/health` |
| D4 | Só `GET` | O agendador escolhido permite configurar o método. `HEAD` entra se um monitor futuro exigir |
| D5 | Sem autenticação nem limite por IP | A resposta é fixa, não lê dados e custa menos que um `404` com envelope |
| D6 | Intervalo de 10 minutos no agendador | Fica abaixo dos 15 minutos do Render, com folga para um atraso |

## 8. Ajustes em outras specs

Nenhum. A Auth 01 continua valendo sem mudança (Revisão 1).

## 9. Critérios de aceite

- [x] `GET /ping` devolve `200` e exatamente `{"status": "ok"}`, sem autenticação.
- [x] `GET /ping` responde sem abrir sessão nem conexão com o banco.
- [x] `GET /ping` responde também com `ENVIRONMENT=production`.
- [x] `GET /health` continua igual e consultando o banco, e os testes 13 a 16 da Auth 01 passam sem mudança.
- [x] `api-contract.md`, `backend-architecture.md`, `backend/src/core/README.md` e `@/docs/core/README.md` descrevem as duas rotas.
- [x] `python3 .agent/tools/check_harness.py` sem achados.
- [x] Suíte completa do backend passando.

**Depois do deploy (feito pelo usuário, não bloqueia a conclusão da spec):**
- `https://<serviço>.onrender.com/ping` devolve `{"status":"ok"}`.
- Depois de 20 minutos sem uso do app, a API responde sem a espera de cerca de 1 minuto.
- As CU-horas do mês no painel do Neon ficam dentro da cota do plano.

## 10. Casos de teste

`backend/tests/core/test_app.py`. Os casos 1, 2 e 4 usam um `create_app()` próprio com `get_db` substituído por uma função que lança erro, sem a fixture `client`, e por isso não precisam do Postgres.

| # | Caso | Esperado |
|---|------|----------|
| 1 | `GET /ping` sem cabeçalho de autenticação | `200` e `{"status": "ok"}` |
| 2 | No mesmo app, `GET /ping` e depois `GET /health` | `/ping` responde `200`; `/health` falha com o erro do `get_db` substituído (prova que a troca vale e que só o `/health` usa o banco) |
| 3 | `GET /ping` no `production_app` | `200` |
| 4 | `POST /ping` | `405`, com `error.code` `METHOD_NOT_ALLOWED` |
