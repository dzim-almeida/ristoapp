# Roteiro de implementação — série de Configurações

Ordem em que as 18 specs da série são implementadas, com o módulo de cada uma (skill `doc`), o que precisa estar pronto antes e quando o passo termina. Decisões no [acordo](../../docs/settings/ACORDO.md); mapa em [`README.md`](./README.md).

## 1. Passos

| Passo | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|-------|------|----------------------|--------|------------|--------|
| 1 | [Auth 18](../auth/completed/SPEC-18-COMPANY-PROFILE-AUTH.md) | `auth` | Backend | — | `tdd`, `migration` |
| 2 | [Auth 19](../auth/completed/SPEC-19-CNPJ-LOOKUP-AUTH.md) | `auth` | Backend | 1 | `tdd`, `migration` |
| 3 | [Auth 22](../auth/completed/SPEC-22-FRONT-REGISTER-COMPANY-AUTH.md) | `auth` | Frontend | 1, 2 | `tdd`, `design` |
| 4 | [Auth 20](../auth/completed/SPEC-20-MY-ACCOUNT-AUTH.md) | `auth` | Backend | 1 | `tdd` |
| 5 | [Auth 21](../auth/completed/SPEC-21-PASSWORD-SESSIONS-AUTH.md) | `auth` | Backend | 4 | `tdd`, `migration` |
| 6 | [Settings 01](./completed/SPEC-01-PREFERENCES-PARAMETERS-SETTINGS.md) | `settings` | Backend | — | `tdd`, `migration` |
| 7 | [Settings 02](./completed/SPEC-02-COMPANY-SETTINGS.md) | `settings` | Backend | 1, 6 | `tdd`, `migration` |
| 8 | [Tech-spec 17](../tech-spec/completed/SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md) | `tech-spec` | Backend | 6 | `tdd` |
| 9 | [Tech-spec 18](../tech-spec/completed/SPEC-18-FRONT-DEFAULT-MARKUP-TECH-SPEC.md) | `tech-spec` | Frontend | 8 | `tdd` |
| 10 | [Inventory 27](../inventory/completed/SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md) | `inventory` | Backend | 6 | `tdd` |
| 11 | [Settings 03](./completed/SPEC-03-NOTIFICATIONS-SETTINGS.md) | `settings` | Backend | 6 | `tdd`, `migration` |
| 12 | [Inventory 28](../inventory/completed/SPEC-28-NOTIFICATIONS-INVENTORY.md) | `inventory` | Backend | 10, 11 | `tdd` |
| 13 | [UI 17](../components/completed/SPEC-17-SETTINGS-NAV-UI.md) | `components` | Frontend | — | `tdd`, `design` |
| 14 | [NAV-03](../nav/completed/SPEC-03-SETTINGS-NAV.md) | `nav` | Frontend | 13 | `tdd`, `design` |
| 15 | [Settings 04](./completed/SPEC-04-FRONT-HOME-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| 16 | [Auth 23](../auth/completed/SPEC-23-FRONT-ACCOUNT-PAGES-AUTH.md) | `auth` | Frontend | 14, PR 1 | `tdd`, `design` |
| 17 | [Settings 05](./completed/SPEC-05-FRONT-PAGES-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| 18 | [Settings 06](./completed/SPEC-06-FRONT-NOTIFICATIONS-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| — | **Fechamento** (skill `series` §9) | | | todos os passos | `verify`, PR único quando o usuário pedir |

## 2. Pontos de atenção por passo

- **1–3 (empresa e cadastro):** a Auth 18 muda o corpo do cadastro, e a Auth 22 precisa estar no mesmo PR. A migração preenche a razão social; o `downgrade` exige confirmação do usuário. **Pronto quando:** os casos da Auth 18, 19 e 22 passam, e o cadastro completo funciona no navegador com a busca de CNPJ simulada.
- **2 (CNPJ):** `uv add "httpx>=0.28.1"` já aprovado. Nenhum teste chama a BrasilAPI. **Pronto quando:** os 20 casos passam.
- **5 (sessões):** mudar a detecção de reuso exige rodar a suíte inteira do `auth` (refresh e logout), além dos casos novos. **Pronto quando:** os 24 casos passam, e um aparelho encerrado não derruba quem encerrou.
- **6 (módulo novo):** registrar no `main.py`, no `alembic/env.py`, no `core/logging.py` e no `CODEMAP.md`; o teste de arquitetura precisa continuar verde. **Pronto quando:** os 27 casos passam.
- **8 e 10 (constantes saem):** sem parâmetros confirmados, os resultados ficam idênticos aos de hoje. A suíte do `recipes`, do `inventory`, do `production`, do `operational` e do `sales` precisa passar sem mudar as expectativas.
- **11–12 (notificações):** a fonte de varredura é registrada no `main.py`. Conferir a concorrência da varredura com duas sessões. **Pronto quando:** os casos da Settings 03 e da Inventory 28 passam.
- **14 (navegação):** o Meu PIN muda de caminho, com redirecionamento. Os testes do `team` e do `operational` que usam caminhos continuam valendo.
- **15–18 (telas):** cada uma confere o frame do Figma (skill `design`), com os textos exatos das specs.

## 3. Verificação final ponta a ponta (skill `verify`, depois do passo 18)

| Fluxo | Resultado esperado |
|-------|--------------------|
| Cadastro com CNPJ numérico (busca simulada ou real) | Razão social e nome fantasia preenchidos; conta criada; rodapé com o nome do usuário e do restaurante |
| Admin em `/configuracoes` | Quatro grupos; Parâmetros com "Confirmação pendente" |
| Admin salva os Parâmetros sem mudar nada | Aviso some; histórico mostra "Parâmetros confirmados"; a página inicial mostra "Confirmados em …" |
| Admin muda a meta de CMV | A saúde das fichas muda na lista de fichas técnicas |
| Estoquista e cozinheiro em `/configuracoes` | Sem o grupo Restaurante; o cozinheiro vê Meu PIN e não vê Notificações |
| Meu Perfil: trocar o nome | Rodapé e menu atualizados sem recarregar |
| Senha: trocar em uma aba com outra sessão aberta em outro navegador | Continua logado; o outro navegador cai no próximo refresh, sem derrubar a sessão atual |
| Sessões: encerrar uma remota | A remota cai; a lista atualiza |
| Movimentação que leva um insumo abaixo do mínimo | Admin e estoquista recebem a notificação; o sino mostra o ponto |
| Lote com validade dentro do prazo | Aparece "Vence em breve" na Central depois de abrir o sino |
| Impressora e dispositivo: imprimir etiqueta de teste | Janela de impressão abre; o selo e a página inicial mostram o último teste |
| Telas no celular (360 px) | Sem rolagem horizontal; abas roláveis |

## 4. Branches, sessões e gate (skill `series`, opção A, escolhida em 2026-12-01)

- **Backend:** sessão própria na branch `feat/settings` (saída da `develop`), passos 1, 2, 4 a 8 e 10 a 12, nesta ordem: Auth 18, Auth 19, Auth 20, Auth 21, Settings 01, Settings 02, Tech-spec 17, Inventory 27, Settings 03, Inventory 28.
- **Frontend:** sessão própria na branch `feat/settings-front`, saída da `feat/settings`. Passos 3, 9 e 13 a 18, conforme o gate abaixo. Antes de cada passo dependente, faz `git fetch` e confere a spec do backend em `completed/` no `origin`; só então faz `git merge` da `feat/settings`.
- Commit e push autorizados pelo usuário, cada sessão só na sua branch, um commit por spec. Nunca `main`, `develop`, force push ou PR.
- **Entrega:** no fechamento, a `feat/settings-front` volta para a `feat/settings` e sai **um único PR** para a `develop`, só quando o usuário pedir. Revisão desta seção em 2026-12-01: substitui os dois PRs da versão anterior.

### 4.1. Gate do frontend

| Passo do frontend | Espera do backend (spec em `completed/` no `origin`) |
|-------------------|------------------------------------------------------|
| UI 17, NAV-03 | nada, começa já |
| Auth 22 (cadastro) | Auth 18 e Auth 19 |
| Tech-spec 18 (markup padrão) | Tech-spec 17 |
| Auth 23 (telas da conta) | Auth 20 e Auth 21 (e NAV-03 do próprio frontend) |
| Settings 05 (aparência, estação, empresa, parâmetros) | Settings 01 e Settings 02 (e NAV-03) |
| Settings 04 (página inicial) | Auth 21, Settings 02 e Settings 03 (e UI 17 e NAV-03) |
| Settings 06 (notificações) | Settings 03 e Inventory 28 (e NAV-03) |

O backend avisa o frontend (por mensagem, só depois do push) ao concluir: Auth 19, Auth 21, Settings 02, Tech-spec 17, Settings 03 e Inventory 28.

### 4.2. Fora do escopo desta série

Registrado no acordo §7: Tablet e Dark no design, tema escuro aplicado, troca de e-mail, notificações para o cozinheiro, impressão por Bluetooth e fuso horário.
