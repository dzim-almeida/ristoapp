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
5. Repita até esgotar a lista. No final, rode a suíte **completa** do lado afetado.

Nunca altere um teste para fazê-lo passar, a não ser que ele esteja errado em relação à spec. Nesse caso, diga isso explicitamente ao usuário.

---

## 2. Backend (pytest)

| Item | Padrão |
|------|--------|
| Rodar | Em `backend/`: `uv run pytest` · um arquivo: `uv run pytest tests/modules/auth/test_login.py` · um teste: `-k nome` · parar no primeiro erro: `-x` |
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
| Rodar | Em `frontend/`: `npm run test` (watch) ou `npx vitest run` (uma vez) · um arquivo: `npx vitest run src/features/auth/service.test.ts` |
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

## 5. Checklist de saída

- [ ] Cada linha de "Casos de teste" da spec tem teste correspondente.
- [ ] Vi cada teste falhar **por asserção** antes de passar (erro de coleta ou import não conta).
- [ ] Suíte completa do lado afetado passando (cole o resumo da saída no relatório final).
- [ ] Nenhum teste pulado (`skip`, `xfail`, `.only`) sem justificativa combinada com o usuário.
