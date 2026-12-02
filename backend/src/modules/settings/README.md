# `backend/src/modules/settings/` — Configurações

> Preferência de tema de cada usuário e parâmetros operacionais de cada restaurante, versionados.

## Propósito

Guarda o que é configuração e não pertence a outro módulo: o tema escolhido por cada pessoa e os parâmetros operacionais da empresa (faixas de CMV e de margem, markup padrão, estoque crítico e "vence em breve"). Cada salvamento dos parâmetros cria uma versão nova, que forma o histórico, e o `public.py` entrega a versão vigente ao `recipes` e ao `inventory`. Usuário, empresa e sessões continuam no `auth`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: `OperationalParameters`, `get_parameters`, `get_parameters_at` e `notify` |
| `router.py` | Rotas `/api/v1/settings`: preferências (todos), parâmetros e Dados da Empresa com histórico (admin) |
| `schema.py` | Corpos de entrada e saída, com as mensagens de limite exibidas na tela |
| `service.py` | Casos de uso: ler e gravar o tema, ler, confirmar e alterar os parâmetros, montar o histórico |
| `company.py` | Dados da Empresa (admin): lê e edita pelo `auth.public` e grava o histórico das alterações |
| `notifications.py` | Notificações de admin e estoquista: entrega (`notify`), varredura das fontes do `core`, Central e preferências |
| `dependencies.py` | `NotifiedContext`: admin e estoquista (o cozinheiro fica fora das notificações no MVP) |
| `errors.py` | Fábricas dos erros do módulo (`INVALID_PARAMETER_RANGES`) |
| `constants.py` | `Theme`, `OperationalParameters`, `DEFAULT_PARAMETERS` (iguais às constantes antigas) e os limites |
| `database/` | Models `UserPreference`, `ParameterVersion`, `CompanyChange`, `Notification`, `NotificationPreference` e `NotificationSweep` e o repository |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model, validadores).
- Depende do `auth`, só pelo `public.py` (contextos de segurança e Dados da Empresa).
- Quem usa, por `public.py`: `recipes` (Tech-spec 17) e `inventory` (Inventory 27).

## Testes

`backend/tests/modules/settings/`. Rodar: `cd backend && uv run pytest tests/modules/settings`.

## Docs e specs

- [`docs/settings/ACORDO.md`](../../../../.agent/docs/settings/ACORDO.md): decisões do módulo
- [`specs/settings/`](../../../../.agent/specs/settings/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
