---
name: verify
description: Verificação ponta a ponta local do RistoApp. Sobe a stack conferindo as portas, prepara contas de teste, percorre os fluxos no navegador do app e registra a evidência no formato do relatório. Use quando um critério de aceite pedir verificação no navegador, ao fim de uma série de specs e quando o usuário pedir.
---

# Skill `verify` — verificação ponta a ponta

> Caminhos com `@/` são relativos a `.agent/`. Comandos rodam na raiz do repositório, salvo indicação.

## 0. Quando usar

| Situação | Verificação |
|----------|-------------|
| Critério de aceite da spec pede o navegador (sessão, guardas de rota, cookies, refresh, permissões por cargo, formulários reais) | Ao concluir a spec |
| Série de specs | **Uma vez**, ao concluir a última spec, com o roteiro da verificação final da série. Spec do meio só roda antes se tiver critério de navegador (linha acima); os outros fluxos dela entram nesse roteiro |
| Pedido do usuário | Quando ele pedir |
| Spec com tela, sem critério de navegador, fora de série | Não rode; os testes de componente cobrem. Ofereça a verificação no resumo final |
| Trilha leve (`@/AGENT.md` §3.2) | Não rode, salvo pedido |

- O comportamento que só aparece com frontend e backend juntos é o motivo desta skill. Bugs que os testes não pegaram foram achados assim: o alarme falso de roubo no refresh (Spec 06, rev. 5) e os erros velhos do TanStack Form que travavam o envio (Spec 10, rev. 3).
- **Não substitui** os testes da skill `tdd`. Se a verificação achar um bug, ele ganha um teste que o reproduz.
- Mudança só de backend, sem tela: verifique pela API (`curl`), sem navegador.
- Telas novas: a comparação visual com o Figma é da skill `design` §3. Esta skill confere **comportamento**.

## 1. Preparar o ambiente

> Nuvem ou máquina local? Descubra antes com a skill `environment` (`@/skills/environment/SKILL.md`): ela diz o que muda e traz as falhas conhecidas de ambiente.

### 1.1. Conferir as portas antes de subir

```powershell
docker compose ps
Get-NetTCPConnection -LocalPort 5173,8000,5432 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess
```

- Um processo dono da porta que não é desta stack (Vite esquecido de uma worktree `C:\dev\ristoapp-eval-*` em `::1:5173`, stack de outro checkout) **sombreia** o serviço: o navegador abre o servidor errado, sem erro.
- **Não pare processo nem container que você não subiu.** Pergunte ao usuário ou use portas alternativas: `DB_PORT`, `BACKEND_PORT` e `FRONTEND_PORT` (o `CORS_ORIGINS` do compose acompanha o `FRONTEND_PORT`).

### 1.2. Subir a stack

| Opção | Comandos | Quando |
|-------|----------|--------|
| **A (recomendada)** | `docker compose up -d db backend` e o frontend no host pelo `preview_start` com `name: "frontend"` (`.claude/launch.json`) | Quando o frontend vai mudar durante a verificação: o Vite no host recarrega as edições |
| B | `docker compose up -d --build` | Stack inteira em container, como o time roda |

Na opção B, o Vite do container (Windows) **não vê** arquivos editados no host e continua servindo a versão antiga, sem aviso. Antes de testar, confira se o servidor tem o código atual (`curl http://localhost:5173/src/<arquivo>` e procure um trecho novo). Se não tiver, `docker compose up -d --force-recreate --no-deps frontend` (ou `--build`, se mudaram dependências).

Depois de subir:
1. `curl -s http://localhost:8000/health` → `{"status":"ok"}`.
2. Migrações no banco local: o compose troca o comando da imagem por `fastapi dev`, então elas **não** rodam sozinhas. Aplique com `docker compose exec backend alembic upgrade head` (só banco local, `AGENT.md` §6.1).
3. `preview_logs` (opção A) ou `docker compose logs backend` sem erro de inicialização.

### 1.3. Contas de teste

- Dados **fictícios** (nome, e-mail `@example.com` ou `@ristoapp.com.br`, nunca `.local`/`.test`), nunca de uma pessoa real.
- **Admin e restaurante:** prefira o cadastro público (`/cadastro`), que também exercita a tela. Alternativa: o seed (`docker compose exec backend uv run python -m scripts.seed --name ... --email ... --company ... --password ...`). Sem `--password` o seed pede a senha no terminal, o que não funciona numa sessão do agente.
- **Estoquista e cozinheiro:** pela tela de equipe (`/configuracoes/equipe/novo`), que gera a senha provisória.
- Gere uma senha de teste por sessão. **Não a repita no relatório** nem a grave em arquivo versionado.
- As contas ficam no banco local depois da verificação. Diga isso no relatório.

## 2. Percorrer os fluxos

1. **Monte o roteiro antes de começar**, como tabela `# · Fluxo · Resultado esperado`, a partir dos critérios de aceite da spec e, numa série, da verificação final do roteiro (ex.: `@/specs/team/ROTEIRO-IMPLEMENTACAO.md` §4).
2. **Ferramentas do navegador do app:** `navigate`, `find`/`read_page` para conferir textos e estados (prefira ao screenshot), `computer` para clicar e digitar, `form_input` para campos. Tire o screenshot só como evidência final de cada fluxo visual.
3. **A cada fluxo**, confira `read_console_messages` (`onlyErrors`) e `read_network_requests` (4xx/5xx inesperados, chamadas repetidas, payload com dado que não deveria estar lá).
4. **Sessões e permissões:**
   - O access token vale no mínimo 15 min (`ACCESS_TOKEN_EXPIRE_MINUTES`, mínimo 15 no `config.py`): não dá para encurtar. Para provar que uma sessão caiu (desativação, nova senha provisória), force o refresh recarregando a página (o app renova a sessão ao iniciar) ou chame `POST /api/v1/auth/refresh`.
   - Abas do mesmo navegador **compartilham o cookie** de refresh. Para o segundo usuário de um fluxo (ex.: admin age, funcionário perde a sessão), use "Sair" e entre de novo, ou faça a segunda sessão pela API: `curl` com cookie jar (`-c`/`-b`) e o header `Origin` do frontend, que o refresh exige.
   - Rota proibida: abra pelo endereço (ex.: `/configuracoes/equipe` como estoquista) e confira "Acesso negado".
5. **Componentes Reka UI** (menus, diálogos, selects) com o painel do navegador em segundo plano: as animações congelam e o conteúdo fechado continua no DOM. Leia o estado por `data-state`/`aria-expanded`, não pela presença do elemento. Detalhes em `@/docs/components/learn/`.

### 2.1. Limite de tentativas (`@/AGENT.md` §7)

- Screenshot em branco ou painel que não desenha: leia o estado por `read_page`/`find` e siga. Não repita o screenshot.
- Uma ação (clique, navegação, subir um serviço) falhou duas vezes com o mesmo sintoma: pare. Se for ambiente (painel em segundo plano, Docker, porta, sandbox), marque o fluxo como "Não verificado" no relatório, com o motivo, e passe para o próximo.
- Não espere em laço por um serviço que não sobe: `docker compose logs` uma vez, e depois reporte.

## 3. Achou um problema

- **Bug no escopo da spec ativa:** escreva primeiro o teste que o reproduz (skill `tdd`). Se o teste de componente não reproduz, simule o uso real (ex.: `blur` depois de `setValue`, `tdd` §5.2). Depois corrija e verifique de novo no navegador.
- **Bug em outra spec ou módulo:** é divergência (skill `doc` §5). Pare, descreva o fluxo, o esperado e o observado, e pergunte. Aprovada a correção, ela entra como nota de revisão na spec dona do código (como a Spec 06, rev. 5).
- **Não "conserte" o roteiro** para o fluxo passar. Se o esperado estava errado, isso é decisão do usuário.

## 4. Encerrar

- Pare só o que você subiu: `preview_stop` no frontend e `docker compose stop` (ou `down` **sem** `-v`) nos serviços que não estavam no ar antes.
- Nunca `docker compose down -v`, `docker volume rm` ou limpeza de dados (`AGENT.md` §6.3).

## 5. Relatório

```markdown
### Verificação ponta a ponta — <spec ou série>
- Ambiente: opção A/B, portas, commit `<hash>`
- Contas: <papéis usados> (dados fictícios; senhas não registradas; contas mantidas no banco local)

| # | Fluxo | Esperado | Resultado | Evidência |
|---|-------|----------|-----------|-----------|
| 1 | Admin abre Configurações → Equipe | Lista com o admin e o selo "Você" | ✅ | screenshot / texto lido |

- Console e rede: sem erros | <lista>
- Achados: <bug, onde, teste que o reproduz, status>
- Não verificado: <fluxo> — <motivo> (ex.: Docker indisponível)
```

Fluxo **não verificado** que é critério de aceite mantém a spec em `active/` (skill `doc` §6). Diga o motivo e o que falta.

Quando o projeto adotar testes automatizados de navegador (Playwright, adiado na Spec 10 §11), os fluxos estáveis desta skill viram testes e o roteiro manual fica só para o que ainda não foi automatizado.
