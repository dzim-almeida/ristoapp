---
name: tdd
description: Desenvolvimento guiado por testes (red-green-refactor) no RistoApp, com pytest + anyio + PostgreSQL real no backend e Vitest + @vue/test-utils no frontend. Transforma a tabela "Casos de teste" da spec em testes que falham antes do código. Use para qualquer código novo ou mudança de comportamento.
---

# Skill `tdd` — Red → Green → Refactor

> Caminhos com `@/` são relativos a `.agent/`.

## Princípio

Nenhuma linha de código de produção sem um teste falhando que a exija. As specs já trazem uma tabela **"Casos de teste"**: ela é o backlog de testes. Cada linha vira pelo menos um teste.

---

## 1. Ciclo

1. **Listar** os casos da spec ativa (tabela "Casos de teste" + "Critérios de aceite" que sejam testáveis). Escolha o próximo caso: o mais simples que ainda não passa.
2. **Red** — escreva **um** teste para esse caso. Rode e **confirme que falha pelo motivo certo** (asserção, não erro de import ou de sintaxe). Teste que passa de primeira é suspeito: revise.
   - **Erro de coleta, import ou `ValidationError` na importação não conta como Red.** Se o teste não chega a rodar porque o símbolo ainda não existe (ou o módulo antigo quebra ao ser importado), crie antes o **esqueleto mínimo**: assinaturas, classes e campos vazios, sem comportamento. Aí rode de novo e veja a falha por asserção.
   - Não escreva a tabela inteira de casos de uma vez. Um teste por ciclo; no máximo, agrupe casos que exercitam **a mesma** linha de código (ex.: vários valores fora de faixa do mesmo campo, via `parametrize`).
3. **Green** — escreva o **mínimo** de código para o teste passar. Sem antecipar casos futuros.
4. **Refactor** — com tudo verde, melhore nomes, remova duplicação e ajuste às regras de arquitetura. Rode a suíte de novo.
5. Repita até esgotar a lista. Nos ciclos, rode só o teste do caso (ou o arquivo dele). No final, a verificação completa (§6), uma vez.

Nunca altere um teste para fazê-lo passar, a não ser que ele esteja errado em relação à spec. Nesse caso, diga isso explicitamente ao usuário.

---

## 2. Backend (pytest)

| Item | Padrão |
|------|--------|
| Rodar | Em `backend/`: `uv run pytest` · um arquivo: `uv run pytest tests/modules/auth/test_login.py` · um teste: `-k nome` · parar no primeiro erro: `-x` · só os que falharam na última rodada: `--lf -x` |
| Local | `tests/` espelha `src/`: `tests/core/...`, `tests/modules/{module}/test_<assunto>.py` |
| Async | `@pytest.mark.anyio` + fixture `anyio_backend` que retorna `"asyncio"` em `tests/conftest.py` (o plugin já vem com o FastAPI) |
| Banco | **PostgreSQL real** (banco de testes separado, configurado pelo `.env.test`). **Nunca SQLite** |
| Schema | `alembic upgrade head` **uma vez por sessão de testes** (valida também a migração). Não use `Base.metadata.create_all()` |
| Isolamento | Cada teste roda numa transação desfeita (rollback) ao final |
| API | `httpx.AsyncClient` + `ASGITransport(app=app)` |
| Rotas protegidas de exemplo | Criadas só no teste (um `APIRouter` registrado no app de teste), nunca em `src/` |
| Nome | `test_<comportamento>_<condição>` em inglês. Ex.: `test_login_returns_401_when_password_is_wrong` |
| Referência à spec | Docstring curta com o id do caso: `"""Spec 05 · case 07."""` |

**Obrigatório em todo módulo de negócio:** pelo menos um teste de **isolamento de tenant** por operação (ler, atualizar, apagar e referenciar registro de outra empresa → 404). Ver Spec 08 §5.

## 3. Frontend (Vitest)

| Item | Padrão |
|------|--------|
| Rodar | Em `frontend/`: `npm run test` (watch) ou `npx vitest run` (uma vez) · um arquivo: `npx vitest run src/features/auth/service.test.ts` · os testes que cobrem os arquivos tocados: `npx vitest related --run src/features/auth/service.ts` |
| Pré-requisito | Se o Vitest ainda não estiver instalado, a instalação está prevista na Spec 09 §9. **Confirme com o usuário** antes de instalar, se a spec ativa não for a 09 |
| Local | `*.test.ts` **ao lado** do arquivo testado |
| Ambiente | `jsdom`; componentes com `@vue/test-utils` (`mount`) |
| HTTP | `axios-mock-adapter` no cliente de `shared/api`. Nunca chamar a API real |
| Store | `setActivePinia(createPinia())` no `beforeEach` |
| O que testar | Comportamento visível (texto, eventos emitidos, chamadas feitas, navegação), não detalhes internos |
| Nome | `describe('<Unidade>')` + `it('<does something> when <condition>')` em inglês |

---

## 4. O que é um bom teste aqui

- **Um comportamento por teste.** Arrange / Act / Assert visíveis.
- **Determinístico:** sem depender de hora atual (injete ou congele o tempo), ordem de execução ou rede.
- **Dados mínimos:** fábricas/fixtures pequenas; nada de dump de banco.
- **Casos de borda da spec** (limites de tamanho, formatos inválidos, duplicidade) valem mais que muitos casos felizes.
- **Mocks só na fronteira** (HTTP no frontend, relógio, serviços externos). No backend, o banco é real.

## 5. Armadilhas conhecidas

Aprendizados de sessões anteriores que viraram padrão (promovidos de `docs/_shared/learn/`, 2026-10-05).

### 5.1. Backend

| Situação | O que fazer |
|----------|-------------|
| Banco dos testes | `uv run pytest` usa uma branch efêmera do Neon (precisa do `.env.test` e de internet). `TEST_DB=local` usa o banco `ristoapp_test` do compose, criado sozinho se não existir. **Ciclos e a verificação completa de cada spec com `TEST_DB=local`. A suíte sem `TEST_DB` (Neon) roda uma vez, antes do PR: no fim da série ou da spec avulsa.** Com a 5432 ocupada, suba o banco com `DB_PORT=5433 docker compose up -d db` e passe `TEST_DATABASE_URL` com a mesma URL do compose na porta 5433 |
| Event loop no Windows | O psycopg async não roda no `ProactorEventLoop`. A fixture `anyio_backend` (escopo `session`) do `tests/conftest.py` já devolve `("asyncio", {"loop_factory": asyncio.SelectorEventLoop})` no Windows: não mexa nela. Evite `TestClient` (roda o app em outro loop); se for inevitável, `backend_options={"loop_factory": asyncio.SelectorEventLoop}` |
| Teste de concorrência | `asyncio.gather` não garante sobreposição, e a sessão de teste compartilhada (conexão única com rollback) nunca mostra lock. Use sessões reais (`async_sessionmaker(db_engine)`, limpeza por `DELETE` direcionado) e um wrapper no repository com `await asyncio.sleep(...)` logo após a leitura crítica. **Prove o teste:** remova a proteção (lock, constraint) e veja falhar |
| "Não bloqueia o event loop" | Não conte ticks de `asyncio.sleep` curto: no Windows o timer tem ~15 ms. Registre `threading.get_ident()` dentro da função e compare com a thread do loop. Rode testes que envolvem tempo várias vezes antes de concluir |
| E-mails em testes, fixtures, seeds e exemplos | Domínios comuns (`@ristoapp.com.br`, `@example.com`). O `EmailStr` recusa `.local`, `.test` e `localhost` |

### 5.2. Frontend

| Situação | O que fazer |
|----------|-------------|
| Tipos | O Vitest não checa tipos. Antes de concluir, rode `npx vue-tsc --noEmit -p tsconfig.app.json` junto com os testes (pega `erasableSyntaxOnly`, uniões de props, `z.input`) |
| Formulário (TanStack Form) | `setValue` não dispara `blur`. Simule o preenchimento real: `setValue` seguido de `trigger('blur')` em cada campo. Só assim o teste reproduz erros que dependem do blur |
| Navegação real (`window.location`) | No jsdom, `location` não pode ser espionado nem trocado. Receba a função como opção com padrão real (como `createAppRouter(history, { reload })`) e passe um `vi.fn()` |
| Teste de rota com o router real | A primeira navegação compila as views preguiçosas dentro do tempo do teste e estoura os 5 s sob carga. Se o teste só confere destino e guarda, troque as views por stub no topo (`vi.mock('./views/XView.vue', () => ({ default: { render: () => null } }))`). Se o arquivo monta páginas reais, compile-as uma vez num `beforeAll` com prazo de 60 s |
| Cache do vue-query com `gcTime: 0` | A mutação só sai do `MutationCache` no próximo ciclo. Espere `await new Promise((resolve) => setTimeout(resolve, 0))` antes de conferir. Para um segredo nem chegar ao estado da mutação, grave o resultado direto numa ref e não devolva nada (como o `useMemberActions`) |
| Asset importado | Arquivo com menos de 4 KB vira `data:` no Vite (e no Vitest). Compare com a URL importada do próprio asset (`toBe(url)`), nunca com `toContain('<nome>.svg')` |

Armadilhas dos componentes Reka UI (foco devolvido num `setTimeout`, setas no jsdom) estão em `@/docs/components/learn/`, lidas nas tarefas do módulo `components`.

## 6. Checklist de saída (verificação completa)

A verificação completa roda **uma vez**, depois da última mudança de código, e a skill `code-review` reaproveita a saída. Só rode de novo se o código mudou depois dela.

| Lado | Comandos |
|------|----------|
| Backend (em `backend/`) | `TEST_DB=local uv run pytest` (PowerShell: `$env:TEST_DB="local"; uv run pytest`). Antes do PR (fim da série ou da spec avulsa), também `uv run pytest` sem `TEST_DB` (§5.1) |
| Frontend (em `frontend/`) | `npx vitest run`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` |

- [ ] Cada linha de "Casos de teste" da spec tem teste correspondente.
- [ ] Vi cada teste falhar **por asserção** antes de passar (erro de coleta ou import não conta).
- [ ] Verificação completa do lado afetado passando (cole o resumo da saída no relatório final).
- [ ] Nenhum teste pulado (`skip`, `xfail`, `.only`) sem justificativa combinada com o usuário.
