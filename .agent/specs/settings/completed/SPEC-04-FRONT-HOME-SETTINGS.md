# Settings 04 — Página inicial de Configurações

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | UI 17 (`BaseNavCard`), NAV-03 (grupos e rota-mãe), Auth 20 (`/auth/me`), Auth 21 (`/auth/sessions`), Settings 01–03 (preferências, empresa, parâmetros e preferências de notificação) |
| Bloqueia     | — |
| Referência   | [acordo](../../../docs/settings/ACORDO.md) decisões 1, 2, 6, 7 e 21; Figma "00 · Configurações" (`1433:2031`, `1434:2091`, `1434:4534`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02):** ajustes da implementação, sem mudar o comportamento pedido:
> - **Notificações** aparece só quando a rota `preferencias-notificacao` existe (chega com a Settings 06). O filtro geral é `router.hasRoute` mais o `meta.roles` da rota, então nenhum card leva a uma página que o cargo não abre.
> - **Tema:** a leitura de `/settings/preferences` não é feita. O status de Aparência é fixo ("Tema claro · escuro em breve", decisão 25), e a leitura não mudaria o texto.
> - **Singular** para contagem 1 em todos os status ("1 alerta ativo · 1 obrigatório", "1 colaborador ativo"), como já pedido para sessões e dispositivos.
> - **Avatar** do resumo em 40 px (`BaseAvatar` `md`), o maior tamanho do sistema; o Figma pede 56 px.
> - **Card de resumo:** a área do card leva ao perfil com o clique do mouse; pelo teclado, o caminho é o botão "Ver meu perfil" (um só destino, sem link dentro de link). O selo do cargo usa o rótulo da sessão quando `/auth/me` falha.
> - **Cache:** empresa e parâmetros reaproveitam as chaves da Settings 05 (`settingsKeys.company()`, `settingsKeys.parameters()`), uma leitura só para a página inicial e a página de destino.
> - **Fora da lista do §5 (apoio do próprio módulo):** `types.ts` (tipos das leituras) e `useLastPrintTest.ts` (exporta `readLastPrintTest` para o status da impressora).

---

## 1. Objetivo

Criar a página `/configuracoes`, com:
- o **card de resumo da conta**, clicável e com o botão "Ver meu perfil";
- os **cards agrupados** das páginas que o cargo pode abrir, cada um com ícone próprio e uma linha de status.

## 2. Escopo

**Dentro do escopo:** a view `SettingsHomeView`, o service e os schemas das leituras de status, e os cards filtrados pelo `meta.roles` das rotas.
**Fora do escopo:** as páginas de destino (Auth 23, Settings 05 e 06).

## 3. Inventário do Figma

- Título "Configurações", com a descrição "Gerencie sua conta, suas preferências, esta estação de trabalho e o restaurante."
- **Card de resumo:**
  - avatar com as iniciais (56 px);
  - nome (18 semibold);
  - selo do cargo, seguido de "{restaurante} · {e-mail}";
  - botão "Ver meu perfil".

  O card inteiro leva ao Meu Perfil (decisão 6).
- **Grupos**, cada um com o título (16 semibold) e uma grade de 3 colunas com `BaseNavCard`. O grupo Restaurante leva o selo "Admin".

| Grupo | Card (título · descrição) | Ícone (lucide) | Status | Papéis |
|-------|---------------------------|----------------|--------|--------|
| Minha Conta | Senha e Segurança · "Troque sua senha e veja como recuperar o acesso." | `Lock` | — (sem status) | todos |
| | Sessões Ativas · "Aparelhos conectados à sua conta." | `MonitorSmartphone` | "{n} aparelhos conectados" (1: "1 aparelho conectado") | todos |
| | Termos e Privacidade · "Documentos e versões que você aceitou." | `FileText` | "Aceitos em {dd/mm/aaaa}" ou, sem aceite, "Aceite não registrado" (atenção) | todos |
| | Meu PIN · "PIN de 4 dígitos para as ações no aparelho da cozinha." | `KeyRound` | — | cozinheiro |
| Preferências | Aparência · "Tema claro, escuro ou do sistema." | `Sun` | "Tema claro · escuro em breve" | todos |
| | Notificações · "Quais alertas você quer receber." | `Bell` | "{n} alertas ativos · 2 obrigatórios" | admin, estoquista |
| Estação de Trabalho | Impressora e dispositivo · "Etiqueta de teste e pareamento deste aparelho com a cozinha." | `Printer` | "Último teste {hoje, 08:12 \| dd/mm, HH:mm}" ou "Nenhum teste neste aparelho" (atenção) | todos |
| Restaurante | Dados da Empresa · "Razão social, contato e endereço." | `Building2` | "{nome exibido} · {cidade}/{UF}" (sem endereço: só o nome) | admin |
| | Parâmetros Operacionais · "Metas de CMV, markup e alertas de validade." | `SlidersHorizontal` | "Confirmados em {dd/mm/aaaa}" ou "Confirmação pendente" (atenção) | admin |
| | Equipe · "Funcionários, cargos e acessos." | `Users` | "{n} colaboradores ativos" | admin |
| | Dispositivos operacionais · "Aparelhos compartilhados da cozinha e alertas de PIN." | `Tablet` | "{a} ativos · {p} aguardando" (zeros omitidos; nenhum: "Nenhum aparelho cadastrado") | admin |

A descrição de Dados da Empresa difere do Figma ("…endereço e fuso horário."): o fuso saiu do escopo (decisão 36).

## 4. Dados (consultas)

| Leitura | Endpoint | Para quem |
|---------|----------|-----------|
| Resumo da conta e termos | `GET /api/v1/auth/me` | todos |
| Sessões | `GET /api/v1/auth/sessions` (conta os itens) | todos |
| Tema | `GET /api/v1/settings/preferences` | todos |
| Preferências de notificação | `GET /api/v1/settings/notification-preferences` | admin, estoquista |
| Empresa | `GET /api/v1/settings/company` | admin |
| Parâmetros | `GET /api/v1/settings/parameters` | admin |
| Equipe | `GET /api/v1/team/members/summary` | admin |
| Dispositivos | `GET /api/v1/operational/devices` (conta por situação) | admin |
| Último teste de impressão | `localStorage` (chave da Settings 05) | todos |

- Cada leitura tem o próprio `useQuery`, com schema zod próprio no `settings`. As features não se importam, e é o mesmo padrão do estoque lendo o status de vendas (`CODEMAP.md`).
- **Falha ou carregamento de uma leitura não bloqueia a página:** o card aparece sem a linha de status.
- O resumo da conta mostra um esqueleto (`BaseSkeleton`) enquanto `/auth/me` carrega. Se `/auth/me` falhar, mostra o nome e o cargo da sessão (store) e esconde o e-mail.

## 5. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/features/settings/views/SettingsHomeView.vue` | criar |
| `frontend/src/features/settings/components/AccountSummaryCard.vue` | criar |
| `frontend/src/features/settings/components/SettingsGroupGrid.vue` | criar |
| `frontend/src/features/settings/service.ts` | criar (leituras do §4) |
| `frontend/src/features/settings/schemas/home.schema.ts` | criar |
| `frontend/src/features/settings/composables/useSettingsStatuses.ts` | criar (monta o status de cada card) |
| `frontend/src/features/settings/route.ts` | alterar (rota índice da rota-mãe → `SettingsHomeView`) |
| `frontend/src/features/settings/README.md` | alterar |
| Testes `SettingsHomeView.test.ts`, `useSettingsStatuses.test.ts`; story `SettingsHomeView.stories.ts` | criar |

## 6. Critérios de aceite

- [x] Os três cargos veem só os cards que podem abrir; o cozinheiro vê Meu PIN e não vê Notificações nem Restaurante.
- [x] Status conforme o §3, com tom de atenção onde indicado.
- [x] Uma leitura falhando não esconde nenhum card nem mostra erro na página.
- [x] Card de resumo e cards navegam por teclado.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 7. Casos de teste

1. Admin: os quatro grupos e os 11 cards da tabela, menos Meu PIN.
2. Estoquista: sem o grupo Restaurante; com Notificações.
3. Cozinheiro: Meu PIN em Minha Conta; sem Notificações e sem Restaurante.
4. Sessões: 3 itens → "3 aparelhos conectados"; 1 → "1 aparelho conectado".
5. Parâmetros com `confirmed: false` → "Confirmação pendente", em tom de atenção.
6. Empresa sem endereço → só o nome exibido.
7. Dispositivos: 1 ativo e 1 pendente → "1 ativo · 1 aguardando"; lista vazia → "Nenhum aparelho cadastrado".
8. Último teste de impressão ausente → "Nenhum teste neste aparelho", em atenção.
9. Falha em `/settings/company`: o card Dados da Empresa aparece sem status.
10. Clicar no card de resumo ou em "Ver meu perfil" leva a `/configuracoes/perfil`.
