# `settings` — Configurações

> **Situação:** em planejamento; ACORDO fechado (decisões 1–43). Nada implementado além da rota-mãe atual (`frontend/src/features/settings/`, Team 04 e Operational 06). A implementação só começa depois de fechadas as divergências do [`ACORDO.md`](./ACORDO.md) e aprovadas as specs.

## Objetivo

Concentrar, num só lugar, o que cada pessoa pode ver e mudar sobre a própria conta, as próprias preferências, o aparelho em que está e, para o admin, o restaurante. Configurações **não substitui** os domínios de autenticação, equipe, estoque, fichas técnicas, produção e dispositivo operacional: integra as telas deles na navegação e guarda só o que é dele (preferências e parâmetros por empresa).

Origem: documento de produto "RistoApp — Módulo de Configurações, Etapas 1 e 2" (2026-11-26), em [`anexos/`](./anexos/RistoApp_Configuracoes_Etapas_1_e_2.docx).

## Arquitetura de informação (aprovada no design em 2026-11-30)

| Grupo | Páginas | Quem vê |
|-------|---------|---------|
| Minha Conta | Senha e Segurança · Sessões Ativas · Termos e Privacidade · Meu PIN (só cozinheiro). O Meu Perfil abre pelo card de resumo da conta | Todos |
| Preferências | Aparência · Notificações (só as preferências individuais; admin e estoquista) | Todos |
| Estação de Trabalho | Impressora e dispositivo | Todos |
| Restaurante | Dados da Empresa · Parâmetros Operacionais · Equipe · Dispositivos operacionais | Admin |

- `/configuracoes` é uma **página inicial com cards agrupados**, aberta a todos os logados. Cada página tem "← Configurações", o nome do grupo e uma única linha de abas com as páginas do mesmo grupo (sem abas quando o grupo tem uma página só, e em Equipe).
- Breadcrumb com o nível do grupo: Início › Configurações › Grupo › Página.
- **Central de Notificações** é uma página própria fora de Configurações, aberta pelo sino do cabeçalho.
- Rodapé do menu lateral: avatar com as iniciais do usuário, nome do usuário e, abaixo, o nome do restaurante. O menu do avatar no cabeçalho reúne dados da conta, atalhos e "Sair".

Frames: [`figma/LINKS.md`](./figma/LINKS.md).

## Fronteiras

| Módulo | É dono de |
|--------|-----------|
| `settings` | Preferências do usuário (tema, notificações), parâmetros operacionais por empresa, a página inicial e a navegação de Configurações |
| `auth` | Usuário, e-mail, senha, sessões (`refresh_tokens`), empresa cadastral, aceite de termos |
| `team` | Membros, cargos e vínculos (tela Equipe) |
| `operational` | Dispositivos operacionais, pareamento e PIN |
| `inventory`, `recipes`, `production` | Os cálculos e eventos que originam alertas e usam os parâmetros |

Decisões, fatos do sistema e divergências: [`ACORDO.md`](./ACORDO.md).
