---
name: code-review
description: Revisão de código do RistoApp baseada em arquitetura do projeto, isolamento multi-tenant, segurança, design patterns, SOLID, YAGNI, DRY, KISS e convenções profissionais de Python/FastAPI e Vue/TypeScript. Produz achados classificados por severidade com arquivo e linha. Use antes de concluir qualquer spec e quando o usuário pedir revisão.
---

# Skill `code-review`

> Caminhos com `@/` são relativos a `.agent/`.

## 0. Escopo e postura

- **O que revisar:** o diff da tarefa (`git diff` + `git diff --staged` + arquivos novos em `git status`). Se o usuário indicar um alvo (branch, arquivo, PR), revise esse alvo.
- **Contra o quê:** a spec ativa, `@/rules/*` e esta checklist.
- **Postura:** revisor sênior, direto e específico. Cada achado aponta `arquivo:linha`, explica o **problema concreto** (o que quebra, para quem, em que cenário) e sugere a correção. Nada de "considere talvez...", nem elogio genérico.
- **Não invente achado.** Se não souber se algo é um problema, verifique (leia o código chamado, rode o teste). Se ainda assim for incerto, classifique como `pergunta`.
- Revisão de código próprio exige o mesmo rigor: releia o diff como se fosse de outra pessoa.
- **Revisão curta** (trilha leve, `@/AGENT.md` §3.2): só §2.1, §2.2 (se o diff tiver consulta em tabela de negócio) e §2.3, sobre o diff. Saída no formato da §3, só com as seções que têm achados. Se a revisão achar algo da trilha completa (endpoint, model, contrato, código de outro módulo), diga isso e pare.

## 1. Severidades

| Severidade | Significado | Bloqueia conclusão da spec? |
|------------|-------------|-----------------------------|
| 🔴 **bloqueante** | Bug, falha de segurança, vazamento entre tenants, perda de dados, violação de regra obrigatória, critério de aceite não atendido | Sim |
| 🟠 **importante** | Problema de design ou manutenção que vai custar caro logo (acoplamento errado, duplicação real, teste faltando para caso da spec) | Sim, salvo acordo explícito com o usuário |
| 🟡 **sugestão** | Melhoria de legibilidade, nome, simplificação | Não |
| ❔ **pergunta** | Dúvida que precisa do usuário ou da spec para decidir | Depende da resposta |

## 2. Ordem da revisão (do mais caro ao mais barato)

### 2.1. Correção e aderência à spec
- [ ] Faz o que a spec pede, e **só** isso? Algo fora do escopo foi implementado?
- [ ] Critérios de aceite e casos de teste da spec cobertos?
- [ ] Casos de borda: vazio, nulo, limites, duplicidade, concorrência (duas abas, dois requests), falha de rede ou banco.
- [ ] Erros tratados no lugar certo, sem engolir exceção (`except: pass`, `catch {}` vazio).

### 2.2. Isolamento multi-tenant (Spec 08 §5.3) — sempre que houver consulta em módulo de negócio
- [ ] Toda consulta em tabela com `TenantMixin` filtra por `ctx.company_id`?
- [ ] Nenhum schema de entrada aceita `company_id` ou `created_by`? (`extra="forbid"`)
- [ ] Registro de outra empresa responde `404`?
- [ ] IDs recebidos no corpo são conferidos contra a empresa do contexto?
- [ ] Nenhum `session.get(Model, id)` em tabela de negócio? `UPDATE`/`DELETE` em massa filtrados?

### 2.3. Segurança
- [ ] Rotas protegidas usam `get_security_context` / `require_roles` corretos?
- [ ] Nada de segredo, token, senha ou hash em log, resposta, erro ou código.
- [ ] Mensagens de erro não permitem enumeração (ex.: "e-mail não existe" vs "senha errada").
- [ ] Entrada validada na borda (Pydantic / zod). SQL sempre parametrizado (SQLAlchemy), nunca string concatenada.
- [ ] Frontend: nenhum `v-html` com dado externo; `redirect` validado (Spec 10); token fora de `localStorage` se a spec diz isso.

### 2.4. Arquitetura (`@/rules/`)
- [ ] Cada arquivo está na camada certa e faz só o que a camada permite?
- [ ] Direção das dependências respeitada (`shared`/`core` não importam features/modules; camada não importa camada acima)?
- [ ] Nenhum import interno entre módulos/features fora dos contratos públicos permitidos?
- [ ] Regra "um arquivo = arquivo; vários = pasta" respeitada?
- [ ] Endpoints novos ou alterados seguem `@/rules/api-contract.md` (checklist da §8)?

### 2.5. Design e princípios

Aplique com critério. O objetivo é código simples de mudar, não código "cheio de padrões".

| Princípio | O que procurar | Cuidado para não exagerar |
|-----------|----------------|---------------------------|
| **YAGNI** | Parâmetros, flags, abstrações, interfaces ou generalizações sem uso atual; código "para o futuro" | Pontos de extensão que a spec já pede não são YAGNI |
| **DRY** | A mesma **regra de negócio** ou conhecimento em dois lugares (validação duplicada front/back fora do previsto, constante repetida, consulta copiada) | Código parecido ≠ conhecimento duplicado. Duplicação entre módulos é preferível a acoplá-los. Abstraia na 3ª repetição, não na 2ª |
| **KISS** | Solução mais complexa que o problema; indireções que não pagam o custo | — |
| **SRP (SOLID)** | Função ou componente com mais de um motivo para mudar (ex.: composable que valida, chama API, formata e navega) | Não fragmentar em arquivos de 3 linhas |
| **OCP / DIP** | Dependência concreta onde a spec pede ponte ou injeção (ex.: `shared/api` × `features/auth`) | Não criar interface para uma implementação única sem motivo |
| **Design patterns** | Uso correto dos padrões já adotados: Repository, Service Layer, Dependency Injection (`Depends`), Adapter/ponte (sessão), Factory (erros `AppError`), Composable, Store | Não introduzir padrão novo sem problema concreto que ele resolva. Padrão novo → `pergunta` |
| **Lei de Demeter / acoplamento** | Cadeias longas (`a.b.c.d`), conhecimento de detalhes internos de outra camada | — |

### 2.6. Convenções profissionais

**Python / FastAPI**
- [ ] PEP 8, tipagem completa no estilo 3.14 (`X | None`), sem `Any` sem motivo.
- [ ] `async` de ponta a ponta. Nenhuma chamada bloqueante (I/O síncrono, `time.sleep`) em rota async.
- [ ] Transação controlada no service. Repository sem `commit`.
- [ ] Erros via `AppError`. Nada de `HTTPException` em service ou repository.
- [ ] Relacionamentos com `selectinload` explícito (models com `lazy="raise"`).
- [ ] Nomes descritivos em inglês. Funções pequenas. Sem código morto ou comentado.

**Vue / TypeScript**
- [ ] `<script setup lang="ts">`, sem `any`, sem `// @ts-ignore` sem justificativa.
- [ ] Props e emits tipados. Nada de mutar props.
- [ ] Estado do servidor em TanStack Query, não em Pinia. Store só com estado de cliente.
- [ ] Resposta da API validada com zod no `service`.
- [ ] Estilo via tokens do `style.css`. Primitivos `Base*` em vez de `<input>`/`<button>` estilizados na mão.
- [ ] Acessibilidade: `label` associado, foco visível, `aria-*` em estados (erro, carregando), contraste.

**Geral**
- [ ] Comentários explicam o **porquê**, não o quê. Tudo em inglês.
- [ ] Sem `print`/`console.log` de depuração esquecido.
- [ ] Sem dependência nova não prevista na spec.

### 2.7. Testes
- [ ] Teste para cada caso da spec, incluindo os de erro e de isolamento de tenant.
- [ ] Testes testam comportamento, não implementação. Nada de mock do que deveria ser real (banco no backend).
- [ ] Suíte passando. Use a saída da verificação completa (skill `tdd` §6) se nenhum código mudou depois dela; se mudou, rode de novo. Nunca presuma.

## 3. Formato da saída

```markdown
## Revisão — <escopo> (<spec>)

**Veredito:** ✅ aprovado | ⚠️ aprovado com ressalvas | ❌ mudanças necessárias

### 🔴 Bloqueantes
1. `backend/src/modules/inventory/database/repository.py:42` — `get_item` busca só por `id`.
   **Problema:** um usuário da empresa A lê um item da empresa B enviando o UUID. **Correção:** adicionar `Item.company_id == ctx.company_id` ao `where`.

### 🟠 Importantes
...
### 🟡 Sugestões
...
### ❔ Perguntas
...

**Verificações executadas:** `uv run pytest` (48 passed), `npx vue-tsc --noEmit -p tsconfig.app.json` (ok)
```

Seções vazias são omitidas. Se não houver achados, diga isso e liste o que foi verificado. O cabeçalho, o **Veredito** e as **Verificações executadas** vão na resposta ao usuário mesmo sem achados: um resumo em texto livre não substitui o bloco.

## 4. Depois da revisão

- Corrija os bloqueantes e importantes (ou peça ao usuário para decidir sobre os que exigem escolha).
- Revise de novo **só o diff das correções**, não o diff inteiro, rodando os testes dos arquivos corrigidos. A suíte completa roda uma vez, ao fim das correções.
- Achado recorrente entre sessões → candidato a aprendizado (`@/rules/session-learnings.md`) ou a regra nova (proponha ao usuário).
