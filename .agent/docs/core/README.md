# ⚙️ Core — RistoApp

Infraestrutura transversal do backend (`backend/src/core/`): configuração, banco, logging e o **contrato das respostas da API**. O `core` não tem regra de negócio e nunca importa de `modules/`.

## Contrato das respostas (Spec CORE-01)

Toda resposta com corpo usa o mesmo envelope, para o frontend ler **um formato só**:

| Tipo | Forma | Schema |
|------|-------|--------|
| Sucesso | `{ "success": true, "data": T }` | `SuccessResponse[T]` |
| Lista paginada | `{ "success": true, "data": [T], "meta": { page, page_size, total_items, total_pages } }` | `PaginatedResponse[T]` |
| Erro | `{ "success": false, "error": { code, message, field, details[] } }` | `ErrorResponse` |

- `204` não tem corpo. `/health` e `/ping` ficam fora do envelope (infraestrutura).
- O `code` do erro é estável e é o que o frontend usa na lógica. A `message` vem em PT-BR, pronta para exibir.
- Os erros de validação (`422`) do FastAPI são normalizados para `VALIDATION_ERROR`, com erros por campo em `details`.

## Por que foi feito assim

- **Envelope com `success`:** escolha do usuário. O campo é redundante com o status HTTP, mas deixa o contrato explícito para qualquer cliente.
- **O router embrulha, o service não:** o service devolve DTOs e lança `AppError`, sem conhecer HTTP (regra de backend §2). O `response_model` tipado mantém o Swagger fiel ao contrato.
- **Paginação por offset:** as telas do MVP são tabelas com páginas numeradas. Cursor fica para quando surgir um caso de rolagem infinita ou tabela muito grande.

## Manter a API acordada (Spec CORE-05)

O plano grátis do Render [dorme após 15 minutos sem tráfego](https://render.com/docs/free). Um agendador externo chama a API de tempos em tempos para evitar isso.

| Rota | Consulta o banco? | Quem chama |
|------|-------------------|------------|
| `GET /health` | Sim (`SELECT 1`) | Health Check Path do Render e diagnóstico manual |
| `GET /ping` | Não | Agendador externo |

1. **cron-job.org:** job `GET https://<serviço>.onrender.com/ping`, a cada 10 minutos, com aviso por e-mail em caso de falha.
2. **Usar o endereço do Render, nunca o da Vercel:** pela Vercel, `/ping` devolve o `index.html` com `200`, e o agendador mostraria sucesso com a API dormindo.
3. **O Health Check Path do Render continua `/health`.** O `/ping` não o substitui.
4. **Acompanhar as CU-horas no painel do Neon:** o Render chama o `/health` a cada poucos segundos, então o banco fica ativo enquanto a API estiver acordada. O mês inteiro consome cerca de 182 CU-horas no compute mínimo, e o plano grátis dá 100 por projeto.
5. **Limites:** as 750 horas grátis do Render cobrem um só serviço ligado o mês inteiro. O Render pode reiniciar o serviço a qualquer momento e desaconselha o plano grátis em produção.
