# Settings 06 — Notificações: preferências, Central e sino

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | NAV-03 (grupo `preferences`), Settings 03 (rotas de notificações), Inventory 28 (dados reais) |
| Bloqueia     | — |
| Referência   | [acordo](../../docs/settings/ACORDO.md) decisões 5, 11, 23, 24, 38 e 39; Figma "06 · Notificações" (`1433:3443`), "11 · Central de Notificações" (`1434:6977`, `1434:4193`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

---

## 1. Objetivo

Criar três peças, só para admin e estoquista (decisão 38):
- a página **Configurações › Notificações**, com as preferências individuais;
- a página própria da **Central de Notificações** (`/notificacoes`), aberta pelo sino (decisão 5);
- o **sino** ativo no cabeçalho, com o ponto vermelho quando há não lidas.

## 2. Escopo

**Dentro do escopo:** as duas páginas, as rotas, o sino com contagem e as ações de leitura.
**Fora do escopo:**
- notificações para o cozinheiro: para ele o sino continua desativado, como hoje (decisão 38);
- abrir o lote ou o insumo a partir da notificação: a notificação de lote não traz o insumo para montar o link. Fica como evolução, e o `entity` da API já permite;
- push, e-mail e WhatsApp.

## 3. Rotas

| Caminho | Nome | `meta` |
|---------|------|--------|
| `/configuracoes/notificacoes` | `preferencias-notificacao` | `title: 'Notificações'`, `description: 'Escolha quais alertas você quer receber. Os alertas chegam pela Central de Notificações, no sino do cabeçalho.'`, `settingsGroup: 'preferences'`, `settingsOrder: 2`, `roles: ['admin', 'stockist']` |
| `/notificacoes` | `notificacoes` | `title: 'Notificações'`, `roles: ['admin', 'stockist']`; fora de Configurações, sem `nav` (não aparece no menu lateral) |

## 4. Telas

### 4.1. Preferências (Configurações › Notificações)

- **Card "Preferências individuais"** ("Escolha os alertas permitidos para seu cargo. As preferências são pessoais."), com uma linha por tipo:

| Tipo | Título | Descrição | Controle |
|------|--------|-----------|----------|
| `lot_expiring` | Lotes próximos ao vencimento | "Lembrete de que um lote está entrando na faixa de atenção." | Interruptor |
| `stock_low` | Estoque abaixo do mínimo | "Aviso quando um insumo atinge o estoque mínimo." | Interruptor |
| `lot_expired` | Lotes vencidos | "Fica sempre ativo para alertar sobre lotes vencidos." | Selo "Obrigatório" e interruptor travado ligado |
| `stock_critical` | Estoque crítico | "Fica sempre ativo para alertar sobre falta de insumos essenciais." | Selo "Obrigatório" e interruptor travado ligado |

- O interruptor grava na hora (`PATCH` com a chave alterada). Erro: volta à posição anterior e mostra "Não foi possível salvar a preferência. Tente de novo." (anunciado).
- Aviso "Onde os alertas aparecem": "Na Central de Notificações (sino no topo da tela). Push, e-mail e WhatsApp estão fora do MVP."

### 4.2. Central de Notificações (`/notificacoes`)

- **Cabeçalho:** título "Notificações", descrição "Alertas operacionais do restaurante. Você vê apenas o que o seu cargo pode consultar." e os botões "Preferências de notificação" (leva a `/configuracoes/notificacoes`) e "Marcar todas como lidas" (desativado sem não lidas).
- **Filtros** (`BaseSegmentedControl`): "Todas · {total}", "Não lidas · {unread}" e "Lidas · {read}", com o filtro na URL (`?filtro=nao-lidas`).
- **Lista paginada:** cada item tem:
  - ícone e selo do tipo: "Vence em breve" (relógio, atenção), "Vencido" (alerta, perigo), "Crítico" (caixa, perigo) e "Abaixo do mínimo" (caixa, atenção);
  - `title`;
  - `detail`, seguido da data:
    - lotes: "Vence {hoje às HH:mm | amanhã às HH:mm | em dd/mm às HH:mm}" ou "Venceu {…}", a partir de `due_at`, no fuso do navegador;
    - estoque: a data de criação ("Hoje, 07:55");
  - selo "Não lida" ou "Lida";
  - botão "Marcar como lida" nas não lidas.
- Os selos combinam ícone e texto, sem depender só da cor (RN-CFG-14–20).
- Texto de rodapé: "Notificações lidas e não lidas ficam disponíveis por 90 dias."
- **Vazio:**
  - "Não lidas" sem itens: "Você está em dia" / "Nenhuma notificação não lida.";
  - "Todas" sem itens: "Nenhuma notificação por aqui" / "Os alertas de estoque e de validade aparecem nesta página."
- **Carregando:** três linhas de `BaseSkeleton`. **Erro:** `BaseAlert` com "Tentar de novo".
- Depois de "Marcar como lida" ou "Marcar todas", invalida a lista e o resumo (sem atualização otimista, padrão do `team`).

### 4.3. Sino (`AppHeader`)

- Admin e estoquista: o sino vira link para `/notificacoes` com o rótulo "Notificações". Com não lidas, mostra o ponto vermelho, e o rótulo acessível vira "Notificações ({n} não lidas)". Na rota `/notificacoes`, o sino aparece no estado ativo (fundo vermelho claro, Figma).
- Cozinheiro e aparelho: sino desativado, como hoje ("Notificações (em breve)").
- **Contagem:** `GET /settings/notifications/summary` pelo composable `useUnreadNotifications` em `shared/layout/MainLayout/`, com schema próprio, porque o `shared` não importa features. A consulta roda na entrada, ao voltar o foco da janela e a cada 60 segundos, e só quando o cargo recebe notificações.
- Erro na contagem: sino sem ponto, sem alerta.

## 5. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/features/settings/views/{NotificationPreferencesView,NotificationCenterView}.vue` | criar |
| `frontend/src/features/settings/components/{NotificationPreferenceRow,NotificationItem}.vue` | criar |
| `frontend/src/features/settings/composables/{useNotificationPreferences,useNotifications,useNotificationActions}.ts` | criar |
| `frontend/src/features/settings/schemas/notifications.schema.ts` | criar |
| `frontend/src/features/settings/service.ts`, `constants.ts` (chaves de cache, rótulos dos tipos), `route.ts`, `README.md` | alterar |
| `frontend/src/router.ts` | alterar (rota `/notificacoes` fora de Configurações) |
| `frontend/src/shared/layout/MainLayout/AppHeader.vue` | alterar (§4.3) |
| `frontend/src/shared/layout/MainLayout/useUnreadNotifications.ts` | criar |
| `frontend/src/shared/layout/README.md` | alterar |
| Testes das views, componentes, composables e do `AppHeader`; stories das duas telas e do cabeçalho com e sem não lidas | criar/alterar |

## 6. Critérios de aceite

- [ ] Preferências gravam na hora, com os obrigatórios travados.
- [ ] A Central lista, filtra, marca como lida e marca todas, com as contagens certas nos filtros.
- [ ] O sino mostra o ponto com não lidas e leva à Central; o cozinheiro não vê o sino ativo nem acessa as rotas.
- [ ] Datas de validade no fuso do navegador.
- [ ] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 7. Casos de teste

1. Preferências: os quatro tipos, com os dois obrigatórios travados e o selo.
2. Desligar "Lotes próximos ao vencimento" envia `PATCH { lot_expiring: false }`; erro volta o interruptor e anuncia a mensagem.
3. Central: filtros com as contagens do resumo; o filtro vai para a URL.
4. Item de lote com `due_at` amanhã às 08:40: "Vence amanhã às 08:40"; vencido ontem: "Venceu ontem às …".
5. "Marcar como lida" chama a rota e invalida a lista e o resumo.
6. "Marcar todas como lidas" desativado sem não lidas.
7. Vazio em "Não lidas": "Você está em dia".
8. Sino: admin com 2 não lidas mostra o ponto e o rótulo "Notificações (2 não lidas)"; sem não lidas, sem ponto.
9. Sino: cozinheiro com o sino desativado e sem consulta ao resumo.
10. Sino na rota `/notificacoes`: estado ativo.
11. Cozinheiro em `/notificacoes`: "Acesso negado" (guarda).
