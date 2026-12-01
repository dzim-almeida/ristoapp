# Acordo — `settings` (Configurações)

_Última atualização: 2026-12-01 (telefone mantido no formato atual) · Status: **fechado** (decisões 1 a 43, revisão final em 2026-12-01) e design ajustado (seção 6.1). Seções 3 a 5 preenchidas com as 18 specs da série._

Planeja o módulo de Configurações: conta, preferências, estação de trabalho e restaurante num só lugar, respeitando o que cada cargo pode ver e mudar. As specs citarão as decisões pelo número.

**Origem:** documento "RistoApp — Módulo de Configurações, Etapas 1 e 2" (versão consolidada em 2026-11-26, em [`anexos/`](./anexos/RistoApp_Configuracoes_Etapas_1_e_2.docx)) e a revisão do design no Figma em 2026-11-30 ([`figma/LINKS.md`](./figma/LINKS.md)).

---

## 1. Contexto

### 1.1. Material lido

- Documento de produto, seções 1 a 11 (decisões, objetivo, arquitetura de informação, matriz de autorização, MVP, fronteiras, regras RN-CFG-01 a 63, casos de uso UC-CFG-01 a 18, validações e decisões abertas).
- Figma, página "Configurações • Protótipo": telas originais (seções 01 a 04) e a Proposta A aprovada.
- `docs/auth/SUMMARY.md`, `docs/team/SUMMARY.md`, `docs/operational/SUMMARY.md`, ADR-001 do `team`.
- Código: models do `auth`, `features/settings/route.ts`, `router.ts`, rotas do `operational`, constantes de `recipes` e `inventory`, `shared/composables/useLabelPrint.ts`, layout `MainLayout/`.

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | `/configuracoes` é rota-mãe **só de admin** que redireciona para a primeira página; as abas saem do título de cada página filha (`settingsTabs`). Hoje as filhas são Equipe e Dispositivos operacionais | `frontend/src/features/settings/route.ts`; `router.ts` linha 69; Team 04, Operational 06 |
| F2 | Já existe `/minha-conta/meu-pin` (só `cook`), exibido no menu do avatar (`meta.accountMenu`, `AppUserMenu.vue`) | `features/operational/route.ts`; Operational 07 |
| F3 | Já existe o menu do avatar no cabeçalho (`AppUserMenu.vue`) e um card do usuário no rodapé do menu lateral (`AppSidebarUserCard.vue`) | `frontend/src/shared/layout/MainLayout/` |
| F4 | `companies`: `trade_name` **obrigatório** (150), `corporate_name` **opcional** (200), `document` (CNPJ) único e obrigatório no cadastro. Sem telefone, endereço ou fuso | `modules/auth/database/model.py`; `auth/schema.py` (`cnpj: CNPJ`) |
| F5 | `users.phone`: só dígitos, 10 ou 11 (`CHECK phone ~ '^[0-9]{10,11}$'`), validado por `BRPhone`; usado no cadastro e na edição de membro do `team` | `auth/database/model.py`; `core/validators/phone.py`; Team 03 |
| F6 | `users.email` é único e não há fluxo de troca. **Não existe infraestrutura de envio de e-mail** no backend (nenhum provedor, SMTP ou template) | busca por `smtp`, `send_email`, `resend` em `backend/src`: nada |
| F7 | Troca de senha só existe na etapa de senha provisória (`POST /auth/change-password` com token de etapa). Já existe a checagem `PASSWORD_REUSED` | Auth 14 |
| F8 | `refresh_tokens` tem `device_info` (user agent, 255), `is_persistent`, `created_at`, `revoked_at`; a rotação cria uma linha nova por refresh. "Sair de todos os dispositivos" ficou **fora do MVP** do `auth` | `auth/database/model.py`; Auth 07 §6 |
| F9 | Aceite de termos: um único par `terms_accepted_at` + `terms_version` (`TERMS_VERSION = "2026-09"`) para Termos de Uso e Política de Privacidade juntos. Sem histórico | `auth/constants.py`; Auth 14 |
| F10 | A impressão de etiquetas usa a **janela de impressão do navegador** (página 60 × 40 mm), sem saber se a impressora imprimiu. Não há Web Bluetooth no código | `shared/composables/useLabelPrint.ts` (UI-09 D2) |
| F11 | Dispositivo compartilhado já existe no `operational`: o **admin** cadastra o aparelho, gera um código de pareamento, o aparelho guarda um cookie próprio e usa a área `/dispositivo` com PIN | `docs/operational/SUMMARY.md`; Operational 01, 08 |
| F12 | Parâmetros hoje são **constantes de código**, iguais para todas as empresas: `DEFAULT_MARKUP = 2.80`; saúde do CMV `< 28%` rentável e `> 35%` alerta; margem `< 20%` crítica e `> 40%` meta; "vence em breve" = 24 h; estoque crítico = 50% do mínimo | `recipes/constants.py` linhas 36–40; `inventory/constants.py` (`EXPIRING_SOON_HOURS`, `CRITICAL_RATIO`) |
| F13 | Não existe backend de notificações nem mecanismo de eventos ou tarefas agendadas. Os estados "estoque crítico" e "vence em breve" são calculados na leitura | `inventory/database/repository.py`; busca por `notification` em `backend/src`: nada |
| F14 | O frontend não tem tema escuro: nenhum token `dark:` nem `prefers-color-scheme` nas telas | busca em `frontend/src` |
| F15 | Nenhum uso de fuso horário no backend (`ZoneInfo`): datas gravadas em UTC; o navegador formata no fuso local | busca em `backend/src` |
| F16 | Não há trilha de auditoria genérica. O `inventory` tem a própria (`AuditEntityType`, `AuditAction`); tabelas de negócio usam `AuditMixin` (`created_by`) | `inventory/database/model.py`; Auth 08 |
| F17 | Contexto de segurança vem só do JWT; mudança de papel vale no próximo refresh (até 15–30 min) | Auth 08 §4.1 |

---

## 2. Decisões

### Navegação e telas (design aprovado em 2026-11-30)

1. **Quatro grupos:** Minha Conta, Preferências, Estação de Trabalho, Restaurante (admin). Mapa no [`README.md`](./README.md).
2. **`/configuracoes` vira página inicial** com cards agrupados, aberta a todos os logados. A restrição de papel passa para cada página (Restaurante: admin). Substitui o redirecionamento de F1.
3. Cada página tem "← Configurações", o nome do grupo acima do título e **uma única linha de abas** com as páginas do grupo. Sem abas quando o grupo tem uma página e em Equipe.
4. Breadcrumb com o nível do grupo: Início › Configurações › Grupo › Página.
5. **Central de Notificações é página própria**, aberta pelo sino do cabeçalho. Em Configurações › Notificações ficam só as preferências individuais. **Diverge do documento** (§3 põe a Central dentro de Preferências): decisão do usuário.
6. Meu Perfil abre pelo **card de resumo da conta** no topo da página inicial, sem card próprio.
7. Cada card da página inicial tem ícone próprio e uma linha de status (ex.: "3 aparelhos conectados").
8. Rodapé do menu lateral: avatar com as **iniciais do usuário**, nome do usuário em destaque e o nome do restaurante abaixo (nome fantasia; razão social se ausente).
9. Tablet e tema Dark ficam para uma rodada seguinte do design.

### Regras de negócio (documento, seção 1)

10. CNPJ só é alterado pelo suporte; o admin não edita.
11. Notificações: central in-app e preferências individuais no MVP, sem canais externos.
12. Impressora: configurada e testada por aparelho, sem impressora global obrigatória.
13. Todos os parâmetros operacionais previstos entram no MVP.
14. A empresa ganha telefone comercial e endereço estruturado. **(corrigido)** O fuso horário saiu do escopo e do design (decisão 36).
15. ~~Telefone pessoal gravado em E.164 (`+5511999999999`).~~ **(corrigido em 2026-12-01)** O telefone continua no formato atual: só os dígitos nacionais, DDD + número (10 ou 11 dígitos), como o `BRPhone` já grava. Ver decisão 32.
16. ~~E-mail editável com senha atual, confirmação no e-mail novo e aviso ao antigo; sem aprovação do admin.~~ **Suspensa no MVP** pela decisão 22: não há envio de e-mail no sistema.
17. Razão social obrigatória (até 200); nome fantasia opcional (até 150), pode ser igual. Sem fantasia, exibir a razão social.
18. Equipe continua sendo do `team`; `settings` só a integra na navegação, sem importar componentes dela.

### Fechamento das divergências (Etapa 3, 2026-11-30)

Cada decisão cita o ponto da seção 6 que ela fecha. O usuário escolheu entre até cinco alternativas por ponto.

19. **(P1) Impressão pelo navegador.** A página "Impressora e dispositivo" explica a impressão pela janela do navegador (etiqueta 60 × 40 mm, UI-09), oferece "Imprimir etiqueta de teste" e mostra a data do último teste, guardada no próprio aparelho. Bluetooth fica pós-MVP, com ADR própria quando vier.
20. **(P2) Dispositivo compartilhado sem interruptor.** Card de estado: "Este aparelho não é um dispositivo operacional" com "Parear este aparelho" (fluxo atual do `operational`), ou "Pareado como <nome>". Quem habilita é o admin, em Dispositivos operacionais. Fecha a pendência do documento "quem pode ativar o modo dispositivo compartilhado".
21. **(P3) Telas existentes entram na nova navegação.** "Dispositivos operacionais" vira card do grupo Restaurante (admin); "Meu PIN" vira card do grupo Minha Conta, só para o cozinheiro. `/minha-conta/*` redireciona para a página nova em Configurações.
22. **(P4) Troca de e-mail adiada.** O e-mail fica só leitura no Meu Perfil, com o texto "Para alterar, fale com o suporte". A infraestrutura de envio de e-mail vira série própria depois. Os diálogos de troca de e-mail do design saem do MVP.
23. **(P5) Geração das notificações.** Tabela de notificações por usuário no `settings`. Estoque: o alerta nasce na gravação, quando uma movimentação cruza o mínimo ou o crítico (o `inventory` chama o `public.py` do `settings`). Validade: varredura feita quando alguém abre a Central ou o sino, no máximo uma por empresa a cada 15 minutos. Sem agendador externo. Um alerta por entidade e nível, sem repetir.
24. **(P5) Retenção.** Lidas e não lidas ficam 90 dias a partir da criação. Fecha a pendência do documento.
25. **(P6) Tema.** A tela Aparência grava a preferência na conta. Dark e System aparecem como "em breve". O tema escuro completo vira uma série própria da UI, junto com o design Dark (decisão 9).
26. **(P7) Parâmetros por empresa, confirmados pelo admin.** Os parâmetros saem das constantes de código para uma configuração por empresa. Na primeira vez que abrir Parâmetros Operacionais, o admin confirma ou ajusta os valores. Até lá valem os valores de hoje: CMV rentável abaixo de 28% e alerta acima de 35%, margem crítica abaixo de 20% e meta acima de 40%, markup 2,80, estoque crítico em 50% do mínimo, "vence em breve" em 24 h. **(corrigido pela decisão 39)** Sem o nível "atenção".
27. **(P7a) Meta da época.** Os parâmetros são versionados com início de vigência e nunca reescritos. **(esclarecido em 2026-12-01, solução 1)** Hoje tudo usa a versão vigente: as fichas técnicas, únicas consumidoras das metas, são calculadas com o custo atual. As versões já formam o histórico de auditoria (decisão 35), e o `public.py` do `settings` oferece "parâmetros vigentes em uma data" para os relatórios por período quando existirem. O `sales` não muda.
28. **(P7b) Markup só em fichas novas.** Mudar o markup padrão não altera nem sugere recálculo das fichas existentes.
29. **(P7c) Motivo opcional.** Campo "Motivo da alteração" opcional ao salvar Parâmetros e Dados da Empresa, gravado no histórico. Fecha a pendência do documento.
30. **(P8) Cadastro com razão social.** O cadastro público pede Razão social (obrigatória) e Nome fantasia (opcional). A migração preenche a razão social das empresas existentes com o nome fantasia atual; depois a razão social vira obrigatória e o nome fantasia, opcional.
31. **(P8) Busca pelo CNPJ.** Ao digitar um CNPJ numérico válido, o backend consulta a BrasilAPI (sem chave) e devolve razão social, nome fantasia e endereço, todos editáveis. Se falhar ou passar de 3 segundos, o usuário preenche à mão, sem bloquear o cadastro. CNPJ alfanumérico não é consultado. A rota é pública (antes do login), então tem limite de consultas por IP.
32. ~~**(P9) Telefone em E.164.**~~ **(corrigido em 2026-12-01, pedido do usuário)** Sem migração: mantém o formato atual (dígitos nacionais, `CHECK phone ~ '^[0-9]{10,11}$'`, Auth 02/03). A spec Auth 18 (E.164), escrita e não aprovada, foi descartada. Diverge do RN-CFG-09 do documento de origem.
33. **(P10) Sessões.** Lista os aparelhos com sessão ativa (navegador e sistema, tirados do `device_info`, e última atividade), com "Encerrar" em cada um e "Encerrar todas as demais". A troca de senha também encerra as demais. O acesso de quem foi encerrado cai em até 15 minutos (limite conhecido do access token). Revisão a registrar no Auth 07 §6.
34. **(P11) Termos.** Os dois documentos mostram a mesma versão e data de aceite (`terms_version`, `terms_accepted_at`) e os links publicados. Versões separadas e histórico de aceites ficam pós-MVP.
35. **(P12) Auditoria.** As versões dos parâmetros (decisão 27) e das alterações da empresa formam o histórico visível ao admin: quem, quando, antes e depois, motivo. Senha, sessões e perfil ficam em log estruturado do servidor, sem tela.
36. **(P13) Fuso horário fora do escopo.** Sai do cadastro da empresa e do design.

37. **Edição no formulário da página.** Dados da Empresa e Parâmetros editam direto na página e salvam no rodapé do card. Os diálogos "Editar dados da empresa" e "Editar parâmetros operacionais" saem; o diálogo "Histórico de auditoria" fica, com os valores corrigidos.
38. **Notificações sem o cozinheiro no MVP.** Só admin e estoquista recebem notificações. O cozinheiro não tem sino, Central nem a página Preferências › Notificações; fica para uma evolução. Corrige a decisão 11 e a matriz do documento ("Preferências e centro de alertas: Cook — Sim").
39. **Validade com um nível só.** Sai o nível "atenção" (corrige a decisão 26). O prazo "vence em breve" (hoje 24 h) vira parâmetro por empresa, usado nos selos do estoque e nos alertas; "vencido" segue fixo.

40. **Telefone comercial no mesmo formato do pessoal** (dígitos nacionais), com o mesmo validador `BRPhone`. **(corrigido em 2026-12-01)** Antes dizia E.164.
41. **Endereço da busca pelo CNPJ gravado no cadastro**, editável depois em Dados da Empresa (decisão 31).
42. **Limite de consultas por IP na busca de CNPJ** no padrão já usado pelo pareamento do `operational` (Operational 01); o `auth` não tem limitador próprio.
43. **Menu do avatar:** Meu Perfil, Senha e Segurança, Configurações e Sair, mais Meu PIN para o cozinheiro (o `AppUserMenu` atual já lista Meu PIN pelo `meta.accountMenu`).

---

## 3. Consequências

- **Dados:**
  - `companies` ganha razão social obrigatória, nome fantasia opcional, telefone e endereço (Auth 18);
  - `refresh_tokens` ganha `revoke_reason` (Auth 21);
  - o `auth` ganha a tabela `auth_cnpj_lookups` (Auth 19);
  - o `settings` cria as tabelas de preferências, versões de parâmetros, histórico da empresa e notificações (Settings 01 a 03).
- **Comportamento existente que muda:**
  - a detecção de reuso do refresh token passa a valer só para token girado (Auth 21);
  - as faixas de saúde do CMV e da margem, o estoque crítico e o "vence em breve" passam a vir da empresa, com os mesmos valores padrão de hoje (Tech-spec 17, Inventory 27);
  - o cadastro pede a razão social (Auth 18 e 22).
- **Navegação:**
  - `/configuracoes` vira a página inicial aberta a todos;
  - Meu PIN sai de `/minha-conta` para `/configuracoes/meu-pin`;
  - o rodapé do menu lateral e o menu do avatar mudam (NAV-03).
- **Dependências entre módulos:**
  - `settings → auth`;
  - `recipes → settings` e `inventory → settings`;
  - o `core` ganha a interface de fontes de notificação.

## 4. Endpoints e códigos de erro

| Rota | Spec | Erros próprios |
|------|------|----------------|
| `POST /api/v1/auth/register` (corpo novo) | Auth 18 | — |
| `POST /api/v1/auth/cnpj-lookup` | Auth 19 | — (sempre `200` com `status`) |
| `GET/PATCH /api/v1/auth/me` | Auth 20 | `401 ACCESS_TOKEN_INVALID` |
| `POST /api/v1/auth/me/password` | Auth 21 | `400 CURRENT_PASSWORD_INVALID`, `422 PASSWORD_REUSED` |
| `GET /api/v1/auth/sessions`, `DELETE /api/v1/auth/sessions/{session_id}`, `POST /api/v1/auth/sessions/end-others` | Auth 21 | `404 SESSION_NOT_FOUND`, `409 CANNOT_END_CURRENT_SESSION` |
| `GET/PATCH /api/v1/settings/preferences` | Settings 01 | — |
| `GET/PATCH /api/v1/settings/parameters`, `GET /api/v1/settings/parameters/history` | Settings 01 | `422 INVALID_PARAMETER_RANGES` |
| `GET/PATCH /api/v1/settings/company`, `GET /api/v1/settings/company/history` | Settings 02 | `404 COMPANY_NOT_FOUND` |
| `GET /api/v1/recipes/recipes/defaults` | Tech-spec 17 | — |
| `GET /api/v1/settings/notifications`, `…/summary`, `POST …/{notification_id}/read`, `POST …/read-all` | Settings 03 | `404 NOTIFICATION_NOT_FOUND` |
| `GET/PATCH /api/v1/settings/notification-preferences` | Settings 03 | `422 NOTIFICATION_MANDATORY` |

## 5. Mapeamento das specs

18 specs em 6 módulos, todas escritas e aprovadas em 2026-12-01: mapa e dependências em [`specs/settings/README.md`](../../specs/settings/README.md); ordem, pontos de atenção e verificação final no [roteiro](../../specs/settings/ROTEIRO-IMPLEMENTACAO.md).

## 6. Pontos pendentes

### 6.1. Ajustes do design (aplicados em 2026-11-30)

Feitos na seção "Configurações · Light · Proposta A (aprovada)" e no cadastro (frames em [`figma/LINKS.md`](./figma/LINKS.md)):

- Meu Perfil: e-mail só leitura com "Para alterar o e-mail, fale com o suporte." (decisão 22).
- Impressora e dispositivo: impressão pelo navegador, "Imprimir etiqueta de teste" e último teste; card "Dispositivo operacional" com "Parear este aparelho" (decisões 19 e 20).
- Telas novas: 13 · Dispositivos operacionais (admin) e 14 · Meu PIN (cozinheiro), com os textos atuais do `operational`; cards na página inicial e abas nos grupos Restaurante e Minha Conta (decisão 21).
- Aparência: Dark e System "Em breve", sem os selos de exemplo (decisão 25).
- Parâmetros: valores atuais, aviso "Confirme os parâmetros do restaurante", card Estoque crítico (50% do mínimo), validade em um nível (decisão 39), aviso da meta da época e motivo opcional (decisões 26, 27 e 29).
- Dados da Empresa: sem fuso, card "Endereço" e motivo opcional (decisões 29 e 36).
- Termos: versão 2026-09 nos dois documentos (decisão 34).
- Cadastro: CNPJ primeiro, busca na Receita (encontrado e indisponível), razão social e nome fantasia opcional (decisões 30 e 31).
- Página inicial: status atualizados (ex.: "Confirmação pendente" em Parâmetros) e protótipo ligado às telas novas.
- Revisão final (2026-12-01): diálogos de edição de empresa e parâmetros desligados do protótipo (decisão 37); cozinheiro sem sino, sem Central, sem Preferências › Notificações e sem o card na página inicial (decisão 38); validade com um nível só, "Vence em breve" em 24 horas, inclusive no diálogo de auditoria e na Central (decisão 39); botão oculto da troca de e-mail removido.

Sem pendências abertas. Próximo passo: seções 3 a 5 e a divisão das specs (skill `spec`).

### 6.2. Divergências levantadas na Etapa 2 (todas fechadas)

Mantidas como registro do raciocínio. A decisão que fecha cada uma está entre parênteses.


#### Alto impacto

- **P1 (decisão 19). Impressora por Bluetooth.** O documento (RN-CFG-48–54) e a tela 07 pedem pareamento por Web Bluetooth. O sistema imprime pela janela do navegador (F10), decisão já tomada na UI-09. Web Bluetooth só funciona no Chrome/Edge, não no Safari/iOS, e cada modelo de impressora térmica tem um protocolo próprio.
  **Recomendação:** no MVP, "Impressora e dispositivo" mostra como a impressão funciona neste aparelho (janela do navegador, etiqueta 60 × 40 mm), com "Imprimir etiqueta de teste" e a última impressão de teste. Bluetooth fica pós-MVP, com ADR própria.
- **P2 (decisão 20). "Modo Dispositivo Compartilhado".** O documento e a tela 07 têm um interruptor por aparelho, e o documento deixa em aberto quem pode ativá-lo. O `operational` já resolve isso de outro jeito (F11): o admin cadastra e gera o código, e o aparelho é pareado.
  **Recomendação:** trocar o interruptor por um card de estado: "Este aparelho não é um dispositivo operacional" com o botão "Parear este aparelho" (fluxo existente), ou "Pareado como <nome>". A gestão continua em Dispositivos operacionais (admin). Isso fecha a pergunta aberta do documento: quem ativa é o admin.
- **P3 (decisão 21). Páginas que já existem e não estão no design.** "Dispositivos operacionais" (admin, `/configuracoes/dispositivos`) e "Meu PIN" (cozinheiro, `/minha-conta/meu-pin`) (F1, F2).
  **Recomendação:** card "Dispositivos operacionais" no grupo Restaurante e "Meu PIN" no grupo Minha Conta, visível só ao cozinheiro. `/minha-conta/*` passa a redirecionar para `/configuracoes/...`. Exige acrescentar as duas telas no Figma.
- **P4 (decisão 22). Envio de e-mail (troca de e-mail).** A decisão 16 depende de um serviço de e-mail que não existe (F6): provedor, domínio remetente com SPF/DKIM, templates, chave no Render e link de uso único com validade. O documento deixa a validade em aberto; o design diz "expira em 30 m…".
  **Recomendação:** spec de infraestrutura própria no `core` (cliente de e-mail atrás de uma interface, com implementação "console" em dev e testes). Validade do link: 30 minutos. **Pergunta:** qual provedor (ex.: Resend, Amazon SES) e qual domínio remetente? Sem isso, a troca de e-mail sai do MVP e o campo fica só leitura.
- **P5 (decisões 23 e 24). Mecanismo das notificações.** Não há tabela, eventos nem agendador (F13). "Lote vencendo" depende do tempo passar, não de uma gravação.
  **Recomendação:** tabela `notifications` por usuário no `settings`, gerada (a) na gravação, pelo `inventory`, quando o saldo cruza o mínimo ou o crítico, e (b) por uma varredura de validade disparada na leitura da Central e do sino (no máximo uma por empresa a cada 15 min), sem agendador externo. Deduplicação por entidade e nível. Retenção de 90 dias, como diz o design. **Pergunta:** a retenção de 90 dias vale para lidas e não lidas (pendência do documento)?
- **P6 (decisão 25). Tema escuro.** RN-CFG-14–20 pedem light/dark/system aplicado sem piscar. O app não tem nenhum token escuro (F14): seria preciso passar por todas as telas de todos os módulos.
  **Recomendação:** no MVP, gravar a preferência (light/dark/system) e implementar o tema escuro numa série própria da UI, junto com o redesenho Dark que já ficou pendente (decisão 9). Até lá, a tela Aparência mostra Dark e System como "em breve". **Pergunta:** aceita, ou o tema escuro completo entra no MVP?

#### Médio impacto

- **P7 (decisões 26 a 29). Parâmetros por empresa e valores padrão.** Hoje são constantes globais (F12); o design mostra outros valores (meta de CMV 30%, alerta 35%; margem 65% / 60%; validade 7 e 2 dias) e outra semântica (dois níveis de validade, contra "vence em breve" em 24 h).
  **Recomendação:** tabela de parâmetros por empresa no `settings`, com padrão **igual às constantes atuais**, para nada mudar no dia da entrega: CMV 28/35, margem 20/40, markup 2,80, crítico 50% do mínimo. A validade ganha dois níveis, "atenção" e "urgente", com padrão de 3 dias e 24 h, mantendo o "vence em breve" atual como "urgente". `recipes` e `inventory` leem pelo `public.py` do `settings`. Corrigir os valores do design.
  **Perguntas (decisões abertas do documento):** (a) indicadores históricos usam a meta vigente na época ou a atual? Recomendo a atual: é mais simples, e o documento já proíbe reescrever o histórico. (b) Mudar o markup padrão afeta só fichas novas? Recomendo que sim, sem sugerir recálculo. (c) Justificativa obrigatória ao editar parâmetros? Recomendo opcional.
- **P8 (decisões 30 e 31). Razão social e nome fantasia.** A decisão 17 inverte o banco (F4). É preciso migração com preenchimento: `corporate_name` nulo passa a receber o `trade_name`, depois vira `NOT NULL`, e o `trade_name` vira opcional. O cadastro público só pede o nome do restaurante.
  **Pergunta:** o cadastro passa a pedir a razão social? Recomendo que sim, com o nome fantasia opcional, porque o CNPJ já é pedido ali.
- **P9 (decisão 32). Telefone em E.164.** A decisão 15 muda a constraint, o `BRPhone` e as máscaras (F5): migração de `XXXXXXXXXXX` para `+55XXXXXXXXXXX`, e o cadastro e a edição de membro do `team` passam a gravar E.164.
  **Recomendação:** spec do `auth` que troca o validador em um ponto só. A interface continua aceitando só número brasileiro (DDD + número).
- **P10 (decisão 33). Sessões e "encerrar as outras".** Contraria o "fora do MVP" do Auth 07 §6 (F8). A rotação gera uma linha por refresh, então "sessão" = token ativo da cadeia. "Última atividade" = `created_at` do token ativo, e o nome do aparelho sai do `device_info`.
  **Recomendação:** listar os tokens ativos do usuário, com "Encerrar" um a um e "Encerrar todas as demais" (decisão nova no `auth`, registrar como revisão do Auth 07). O access token de quem foi encerrado vale até expirar (até 15 min), limitação já conhecida.
- **P11 (decisão 34). Termos com versões por documento.** O design mostra Termos de Uso v2.1 e Política de Privacidade v2.0. O sistema tem uma versão só para os dois e nenhum histórico (F9).
  **Recomendação:** no MVP, a página mostra os dois documentos com a mesma versão e data de aceite (`terms_version`, `terms_accepted_at`), e os links publicados (`VITE_TERMS_URL`/`VITE_PRIVACY_URL`). Corrigir as versões do design. Histórico de aceite fica pós-MVP.
- **P12 (decisão 35). Auditoria das mudanças sensíveis.** RN-CFG-01–06, RN-CFG-29, UC-CFG-18 e o botão "Histórico de auditoria" pedem trilha de auditoria. Não há trilha genérica (F16).
  **Recomendação:** tabela `settings_audit_log` (quem, quando, o quê, valor anterior e novo) para empresa e parâmetros, e log estruturado para e-mail, senha e sessões. O histórico na tela fica só para os parâmetros e a empresa (admin).

#### Baixo impacto

- **P13 (decisão 36). Fuso horário da empresa.** Nada usa fuso hoje (F15).
  **Recomendação:** no MVP, só guardar o fuso (lista IANA, padrão `America/Sao_Paulo`), sem inferir pelo endereço. Usar o fuso nos cálculos de validade e na exibição fica numa spec posterior, e o campo leva um texto de ajuda dizendo isso.
- **P14 (sem decisão: sem conflito). Cartão "Vínculo com o restaurante" no Meu Perfil.** O documento chama de "vínculo"; o sistema tem um vínculo por usuário (ADR-001). Sem conflito: cargo, empresa, data de entrada e status saem de `company_members`, só leitura.
- **P15 (decisão 8). Rodapé do menu lateral e menu do avatar.** Já existem (F3); o rodapé passa a mostrar o restaurante abaixo do nome (decisão 8). Mudança pequena no `shared/layout`, numa spec do `nav`.
- **P16 (seção 6.1). Ajustes de design antes das specs.** Corrigir os valores dos parâmetros (P7) e as versões dos termos (P11). Tirar da tela Aparência os selos de exemplo ("Conectada", "Atenção", "Falha de conexão"), sobra de design. Acrescentar Dispositivos operacionais e Meu PIN (P3). Substituir o interruptor do dispositivo compartilhado (P2) e o pareamento Bluetooth (P1).

---

## 7. Fora do escopo (registrado)

- Push nativo, e-mail e WhatsApp como canais de notificação (documento §5).
- Múltiplas empresas por usuário (ADR-001).
- Alteração de CNPJ pelo usuário (decisão 10).
- Gestão remota de impressoras e impressão por Bluetooth (decisão 19).
- Troca de e-mail e infraestrutura de envio de e-mail (decisão 22).
- Notificações para o cozinheiro (decisão 38).
- Uso da meta da época em relatórios e no `sales` (decisão 27).
- Tema escuro aplicado nas telas (decisão 25).
- Fuso horário da empresa (decisão 36).
- Versões separadas e histórico de aceite dos termos (decisão 34).
- Personalização avançada por unidade ou cargo; automação analítica e regras de validade por categoria (documento §5).
