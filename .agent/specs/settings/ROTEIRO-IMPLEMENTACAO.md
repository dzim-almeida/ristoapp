# Roteiro de implementação — série de Configurações

Ordem em que as 18 specs da série são implementadas, com o módulo de cada uma (skill `doc`), o que precisa estar pronto antes e quando o passo termina. Decisões no [acordo](../../docs/settings/ACORDO.md); mapa em [`README.md`](./README.md).

## 1. Passos

| Passo | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|-------|------|----------------------|--------|------------|--------|
| 1 | [Auth 18](../auth/SPEC-18-COMPANY-PROFILE-AUTH.md) | `auth` | Backend | — | `tdd`, `migration` |
| 2 | [Auth 19](../auth/SPEC-19-CNPJ-LOOKUP-AUTH.md) | `auth` | Backend | 1 | `tdd`, `migration` |
| 3 | [Auth 22](../auth/SPEC-22-FRONT-REGISTER-COMPANY-AUTH.md) | `auth` | Frontend | 1, 2 | `tdd`, `design` |
| 4 | [Auth 20](../auth/SPEC-20-MY-ACCOUNT-AUTH.md) | `auth` | Backend | 1 | `tdd` |
| 5 | [Auth 21](../auth/SPEC-21-PASSWORD-SESSIONS-AUTH.md) | `auth` | Backend | 4 | `tdd`, `migration` |
| 6 | [Settings 01](./SPEC-01-PREFERENCES-PARAMETERS-SETTINGS.md) | `settings` | Backend | — | `tdd`, `migration` |
| 7 | [Settings 02](./SPEC-02-COMPANY-SETTINGS.md) | `settings` | Backend | 1, 6 | `tdd`, `migration` |
| 8 | [Tech-spec 17](../tech-spec/SPEC-17-SETTINGS-PARAMETERS-TECH-SPEC.md) | `tech-spec` | Backend | 6 | `tdd` |
| 9 | [Tech-spec 18](../tech-spec/SPEC-18-FRONT-DEFAULT-MARKUP-TECH-SPEC.md) | `tech-spec` | Frontend | 8 | `tdd` |
| 10 | [Inventory 27](../inventory/SPEC-27-SETTINGS-THRESHOLDS-INVENTORY.md) | `inventory` | Backend | 6 | `tdd` |
| 11 | [Settings 03](./SPEC-03-NOTIFICATIONS-SETTINGS.md) | `settings` | Backend | 6 | `tdd`, `migration` |
| 12 | [Inventory 28](../inventory/SPEC-28-NOTIFICATIONS-INVENTORY.md) | `inventory` | Backend | 10, 11 | `tdd` |
| — | **PR 1 → `develop`** | | | passos 1 a 12 | `code-review` em cada passo |
| 13 | [UI 17](../components/SPEC-17-SETTINGS-NAV-UI.md) | `components` | Frontend | — | `tdd`, `design` |
| 14 | [NAV-03](../nav/SPEC-03-SETTINGS-NAV.md) | `nav` | Frontend | 13 | `tdd`, `design` |
| 15 | [Settings 04](./SPEC-04-FRONT-HOME-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| 16 | [Auth 23](../auth/SPEC-23-FRONT-ACCOUNT-PAGES-AUTH.md) | `auth` | Frontend | 14, PR 1 | `tdd`, `design` |
| 17 | [Settings 05](./SPEC-05-FRONT-PAGES-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| 18 | [Settings 06](./SPEC-06-FRONT-NOTIFICATIONS-SETTINGS.md) | `settings` | Frontend | 14, PR 1 | `tdd`, `design` |
| — | **PR 2 → `develop`** | | | passos 13 a 18 e verificação final | `verify` |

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

## 4. Branches e entrega

- Branch `feat/settings`, saindo da `develop`, com um commit por spec concluída e a revisão (`code-review`, formato §3) antes de cada commit (`AGENT.md` §7 e §8).
- **PR 1** (passos 1 a 12, com a Auth 22 e a Tech-spec 18) e **PR 2** (passos 13 a 18), os dois para a `develop`.
- Fora do escopo desta série (registrado no acordo §7): Tablet e Dark no design, tema escuro aplicado, troca de e-mail, notificações para o cozinheiro, impressão por Bluetooth e fuso horário.
