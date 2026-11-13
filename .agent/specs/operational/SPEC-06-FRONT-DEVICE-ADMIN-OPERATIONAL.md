# Operational 06 — Administração de dispositivos: lista, pareamento, revogação e alertas

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 01, 02 |
| Bloqueia     | — |
| Referência   | [acordo](../../docs/operational/ACORDO.md) decisões 2, 3, 4, 5, 6, 26, 37; [previews](../../docs/operational/previews/README.md) (`svg/19`, `svg/20`) |

## 1. Objetivo

Tela de Configurações para o admin cadastrar dispositivos, gerar o código de pareamento, revogar e regenerar token e ver os alertas de bloqueio, com layout responsivo para tablet e celular.

## 2. Escopo

**Dentro do escopo**
- Rota `Configurações › Dispositivos operacionais`, só para `admin`.
- Lista de dispositivos com status, data de pareamento e ações.
- Diálogo de cadastro do dispositivo (nome obrigatório).
- Diálogo de código de pareamento com contagem de 10 minutos.
- Revogar e regenerar, com confirmação.
- Lista de alertas de bloqueio.

**Fora do escopo**
- Telas do aparelho: Operational 08.
- "Meu PIN": Operational 07.
- Aviso por e-mail (acordo, P7): fora do MVP.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/operational/route.ts` | criar | Rota `/configuracoes/dispositivos`, `meta.roles: ['admin']` |
| `frontend/src/features/operational/views/DevicesView.vue` | criar | Monta a página |
| `frontend/src/features/operational/components/DeviceTable.vue` | criar | Tabela em desktop e tablet, cartões em celular |
| `frontend/src/features/operational/components/DeviceCreateDialog.vue` | criar | Cadastro |
| `frontend/src/features/operational/components/PairingCodeDialog.vue` | criar | Código e contagem |
| `frontend/src/features/operational/components/DeviceConfirmDialog.vue` | criar | Confirmação de revogar e regenerar |
| `frontend/src/features/operational/components/SecurityAlerts.vue` | criar | Lista de alertas |
| `frontend/src/features/operational/service.ts` | criar | Chamadas HTTP das rotas de admin |
| `frontend/src/features/operational/schemas/device.schema.ts` | criar | Validação de nome com zod |
| `frontend/src/features/operational/types.ts` | criar | Tipos de dispositivo e alerta |
| `frontend/src/features/operational/route.ts` (registro) | alterar | Registrar a rota no `router.ts` |
| `frontend/src/features/operational/**/*.test.ts` | criar | Testes desta spec |

## 4. Contrato consumido

| Ação | Endpoint | Erros tratados na tela |
|------|----------|------------------------|
| Listar | `GET /api/operational/devices` | falha de rede: mensagem com botão tentar de novo |
| Cadastrar | `POST /api/operational/devices` | `422` nome vazio (campo) |
| Gerar código | `POST /api/operational/devices/{id}/pairing-codes` | `409` dispositivo revogado |
| Revogar | `POST /api/operational/devices/{id}/revoke` | `409` já revogado |
| Regenerar | `POST /api/operational/devices/{id}/regenerate` | `409` revogado |
| Alertas | `GET /api/operational/security-alerts` | lista vazia com texto próprio |

`GET /security-alerts` é uma rota nova a ser incluída na spec 02 (retorna eventos `device_blocked` e `operator_blocked` dos últimos 7 dias).

## 5. Schemas (frontend)

- `DeviceCreateSchema`: `name` obrigatório, 1 a 60 caracteres, sem só espaços.
- `DeviceRowSchema`: `id`, `name`, `status`, `paired_at`.
- `SecurityAlertSchema`: `type`, `device_name | null`, `operator_name | null`, `until`, `created_at`.

## 6. Especificação técnica

**Estados visuais:** lista vazia, carregando, erro, dispositivos, e alertas vazios. Dispositivo revogado aparece com status "Revogado" e ações desabilitadas.

**Código de pareamento:** o código aparece uma vez, com contagem regressiva de 10 minutos. Ao zerar, o diálogo mostra "Código expirado" e oferece gerar outro. O código não é guardado em `localStorage` nem na URL.

**Ações destrutivas:** revogar e regenerar pedem confirmação em diálogo próprio. Regenerar avisa que o aparelho atual deixa de operar até parear de novo.

**Responsividade:** em celular, a tabela vira cartões empilhados. Em tablet e desktop, tabela com as ações num menu "⋯" por linha, como no design. Nenhum botão de ação some em celular.

**Teclado:** esta tela não usa teclado de PIN.

**Acessibilidade:** foco volta ao botão que abriu o diálogo ao fechar. A contagem anuncia o fim por `aria-live`.

## 7. Decisões desta spec

1. Código de pareamento só em memória da tela (motivo: decisão 4, código de uso único não deve persistir no navegador).
2. Tabela vira cartões no celular (motivo: decisão 37, responsivo sem tipo de aparelho).
3. Ações em menu "⋯" nas tabelas (motivo: padrão do sistema, pedido do usuário).

## 8. Ajustes em outras specs

- Spec 02: incluir a rota `GET /api/operational/security-alerts`.

## 9. Critérios de aceite

- [ ] Tela só aparece para `admin`; cozinheiro é redirecionado.
- [ ] Cadastro sem nome não envia requisição e mostra o erro no campo.
- [ ] Código aparece com contagem de 10 minutos e some ao sair do diálogo.
- [ ] Revogar e regenerar pedem confirmação.
- [ ] Verificação visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900: sem rolagem horizontal, sem texto cortado, ações acessíveis.
- [ ] Verificação visual comparada ao sistema de design (tokens, componentes de `shared/components/`), não ao HTML do preview.
- [ ] Nenhum teclado na tela neste fluxo.

## 10. Casos de teste

1. Lista renderiza dispositivos e status.
2. Cadastro vazio mostra erro sem chamar a API.
3. Cadastro válido fecha o diálogo e atualiza a lista.
4. Código de pareamento mostra contagem de 10 minutos.
5. Contagem zerada mostra "Código expirado".
6. Revogar exige confirmação e atualiza o status.
7. Regenerar exige confirmação.
8. Dispositivo revogado tem ações desabilitadas.
9. Lista de alertas vazia mostra texto próprio.
10. Visual em 390 × 844: cartões, sem rolagem horizontal.
11. Visual em 1440 × 900: tabela com menu "⋯".
