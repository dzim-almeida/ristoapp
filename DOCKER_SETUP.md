# Docker Setup - RistoApp (Desenvolvimento)

Ambiente Docker configurado para desenvolvimento local com hot-reload.

---

## Quickstart

```bash
# Subir tudo (frontend + backend + banco)
docker compose up --build

# Parar tudo
docker compose down
```

**Acesse:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs

---

## Ambiente separado da importação de movimentações

Execute a partir da raiz deste diretório.

```bash
docker compose -f docker-compose.yml -f compose.stock-movements.yml up --build -d
docker compose -f docker-compose.yml -f compose.stock-movements.yml stop
```

O frontend fica em http://localhost:5175 e a API em http://localhost:8002.
O PostgreSQL usa a porta local 5546 e volume próprio. As migrações são aplicadas na inicialização.
Use o botão **Importar movimentações** e baixe o modelo CSV na página de importação.


## Servicos

| Servico | Tecnologia | Porta | Hot-reload |
|---------|-----------|-------|------------|
| **frontend** | Vue 3 + Vite | 5173 | Sim (src/, public/, index.html) |
| **backend** | FastAPI + uv | 8000 | Sim (src/, main.py, alembic/) |
| **db** | PostgreSQL 16 | 5432 | N/A |

As portas do host podem ser trocadas por variáveis de ambiente: `DB_PORT`, `BACKEND_PORT` e `FRONTEND_PORT` (padrões acima). Os containers não têm nome fixo: o Compose os nomeia como `<pasta>-<serviço>-1`. Assim, duas stacks (ex.: repositório principal e uma worktree) podem rodar ao mesmo tempo, desde que usem portas diferentes:

```bash
DB_PORT=5433 BACKEND_PORT=8001 FRONTEND_PORT=5174 docker compose up -d
```

Para acessar um container, use o nome do serviço (`docker compose exec db ...`), nunca o nome do container.

---

## Banco de Dados

- **User:** `ristoapp`
- **Password:** `ristoapp_dev_password`
- **Database:** `ristoapp`
- **Connection string:** `postgresql+psycopg://ristoapp:ristoapp_dev_password@db:5432/ristoapp`

### Acesso direto
```bash
docker compose exec db psql -U ristoapp -d ristoapp
```

### Migracoes (Alembic)
```bash
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision --autogenerate -m "descricao"
```

---

## Banco Externo (Neon, Supabase, etc.)

Para usar um banco externo ao inves do container local:

```bash
DATABASE_URL="postgresql+psycopg://user:pass@host/db" docker compose up --build
```

O servico `db` ainda sobe, mas o backend usara a URL fornecida.

---

## Volumes Montados (Hot-reload)

**Backend** - alteracoes refletem automaticamente:
- `./backend/src` -> `/app/src`
- `./backend/main.py` -> `/app/main.py`
- `./backend/alembic` -> `/app/alembic`
- `./backend/alembic.ini` -> `/app/alembic.ini`

> Dependencias Python ficam em `/opt/venv` (fora de `/app`), entao o volume mount nao as sobrescreve. Para atualizar deps, rode `docker compose up --build`.

**Frontend** - alteracoes refletem automaticamente:
- `./frontend/src` -> `/app/src`
- `./frontend/public` -> `/app/public`
- `./frontend/index.html` -> `/app/index.html`

> `node_modules` fica dentro do container. Para atualizar deps, rode `docker compose up --build`.

---

## Comandos Uteis

```bash
# Logs de um servico
docker compose logs -f backend
docker compose logs -f frontend

# Status dos containers
docker compose ps

# Shell dentro de um container
docker compose exec backend bash
docker compose exec frontend sh

# Rebuild forcado (apos mudar deps)
docker compose up --build

# Limpar tudo (volumes inclusos)
docker compose down -v
```

---

## Troubleshooting

| Problema | Solucao |
|----------|---------|
| Backend nao encontra `fastapi` | Rode `docker compose up --build` para reinstalar deps |
| DB connection failed | Verifique se o healthcheck passou: `docker compose ps` |
| Porta ja em uso | Pare o servico local ou altere a porta no `docker-compose.yml` |
| Hot-reload nao funciona | Reinicie: `docker compose down && docker compose up --build` |
| Mudou dependencias (pyproject.toml / package.json) | Rode `docker compose up --build` |

---

## Seguranca

As credenciais neste arquivo sao **apenas para desenvolvimento local**. Para producao, use variaveis de ambiente secretas e senhas fortes.

### IP do cliente atras do proxy (CORE-02)

O backend roda com `--proxy-headers --forwarded-allow-ips='*'` (no `backend/Dockerfile` e no `docker-compose.yml`), para `request.client.host` ser o IP do cliente lido do `X-Forwarded-For`. O limite de tentativas do pareamento do Modo Operacional e por IP e depende disso. No Render, o servico so e alcancado pelo proxy da plataforma, entao confiar em `*` nao abre falsificacao de IP. Fora de um proxy confiavel, troque `*` pelos IPs do proxy.

`OPERATIONAL_PAIRING_SECRET` (segredo do HMAC dos codigos de pareamento) e obrigatorio em producao: configure no painel do Render, diferente do `SECRET_KEY`.
