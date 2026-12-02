# Settings 05 — Telas: Aparência, Impressora e dispositivo, Dados da Empresa e Parâmetros

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | NAV-03 (grupos), Settings 01 (preferências e parâmetros), Settings 02 (empresa), UI-09 (`useLabelPrint`, `BaseLabel`), Operational 08 (pareamento) |
| Bloqueia     | — |
| Referência   | [acordo](../../../docs/settings/ACORDO.md) decisões 19, 20, 25 a 29, 35 a 37 e 39; Figma "05 · Aparência" (`1433:3203`), "07 · Impressora e dispositivo" (`1433:3928`), "08 · Dados da Empresa" (`1433:4203`), "09 · Parâmetros Operacionais" (`1433:4464`) e o diálogo "params-auditoria" (`1292:14720`) |

> **Aprovação (2026-12-01):** escrita e aprovada na série com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02, aprovada pela coordenação da série):** o `deviceHttp` chama os handlers do `operational` em todo `401`, e eles levam a pessoa para `/dispositivo/parear` ou `/dispositivo/desativado`. A página sairia de "Impressora e dispositivo".
> - O cliente ganha a opção por requisição `skipDeviceHandlers` (declarada no `AxiosRequestConfig`, como o `skipAuthRefresh`), e o `settingsService.getCurrentDevice` a usa.
> - O `settings` tem schema próprio da resposta (`schemas/device.schema.ts`) e não importa o `operational`.
> - Qualquer falha da leitura deixa o cartão em "não pareado", com o botão de pareamento.
> - Arquivos acrescentados: `shared/api/device.ts`, `shared/api/device.test.ts` e o README de `shared/api`.

> **Revisão 2 (2026-12-02, aprovada pela coordenação da série):** o `BaseAlert` ganha o tom `info` (tokens `info`, `info-soft` e `info-border` da UI-04; ícone padrão `Info`), usado no aviso azul "Confirme os parâmetros do restaurante". Arquivos acrescentados: `shared/components/BaseAlert/` (componente, teste e story).

> **Revisão 3 (2026-12-02, implementação):** contrato conferido no código mergeado da Settings 01 e da Settings 02.
> - **Formatos da API.** Os decimais chegam como texto (`"28.00"`). O histórico traz os nomes da API (`address.city`) e os valores sem formatação, que a tela formata (`35,00%`, `2,80`, `50% do mínimo`, `24 h`, CEP e telefone com máscara).
> - **Textos que a spec não trazia**, tirados do Figma: títulos e descrições dos cards ("Tema da interface", "Identificação da empresa", "Endereço", "Metas de CMV e margem", "Markup padrão", "Estoque crítico", "Validade dos lotes"), "Percentual do estoque mínimo. Padrão atual: 50%.", "horas" e os placeholders do motivo.
> - **Histórico:** uma linha por campo, no `BaseTable`. O motivo fica na faixa `expanded` abaixo da última linha da versão. Sem itens: "Nenhuma alteração registrada." (estado sem desenho).
> - **Etiqueta de teste:**
>   - título "Etiqueta de teste" e o restaurante;
>   - "Impressa em {dd/mm/aa hh:mm}" e "TESTE DE IMPRESSÃO" no lugar da validade;
>   - um QR fixo e a nota "Falhas de impressão não alteram o estoque.".
> - **Padrões do sistema no lugar do frame:**
>   - cards com `BaseSectionHeader`;
>   - ajudas curtas no `hint` do `BaseField`; as longas (CNPJ, Nome Fantasia) abaixo do campo.
> - **Ajuste fora da spec:** a margem do cadeado no `trailing` do `BaseInput` (o contêiner do trailing tem só `pr-0.5`), também no `ProfileForm` da Auth 23.
> - **Fora da lista** (apoio, mesma feature):
>   - `composables/useNotice.ts`, `schemas/device.schema.ts`, `types.ts` e `utils.ts`;
>   - `views/settings-test-utils.ts` e `views/settings-story-context.ts`.
> - **Commits:** um intermediário (`0e4715b`, `wip`), pedido pelo hook de commit, e o desta conclusão.

---

## 1. Objetivo

Criar quatro páginas de Configurações na feature `settings`:
- **Aparência** (todos);
- **Impressora e dispositivo** (todos);
- **Dados da Empresa** (admin);
- **Parâmetros Operacionais** (admin), com o diálogo de histórico.

## 2. Escopo

**Dentro do escopo:** as quatro views, os formulários, o diálogo de histórico (compartilhado entre empresa e parâmetros), as rotas nos grupos e o registro local do último teste de impressão.
**Fora do escopo:** aplicar o tema escuro (decisão 25); impressão por Bluetooth (decisão 19); a gestão de dispositivos, que segue na tela atual (Operational 06).

## 3. Rotas

| Caminho | Nome | Grupo · ordem | Papéis | `title` / `description` |
|---------|------|---------------|--------|-------------------------|
| `/configuracoes/aparencia` | `aparencia` | `preferences` · 1 | todos | "Aparência" / "Escolha o tema que acompanha sua conta em outros dispositivos." |
| `/configuracoes/estacao` | `impressora-dispositivo` | `station` · 1 | todos | "Impressora e dispositivo" / "Configure a impressora e as preferências deste dispositivo." |
| `/configuracoes/empresa` | `dados-empresa` | `restaurant` · 1 | admin | "Dados da Empresa" / "Mantenha os dados cadastrais do restaurante atualizados." |
| `/configuracoes/parametros` | `parametros-operacionais` | `restaurant` · 2 | admin | "Parâmetros Operacionais" / "Defina metas de custo, markup e alertas de validade." |

## 4. Telas

### 4.1. Aparência

- Três opções (`BaseOptionCardGroup`): "Light" ("Claro"), "Dark" ("Escuro") e "System" ("Segue o tema do dispositivo").
- Dark e System ficam desativadas, com o selo "Em breve" (decisão 25). Light aparece selecionada.
- A preferência gravada é lida (`GET /settings/preferences`), mas a tela sempre mostra Light enquanto o tema escuro não existir. Sem gravação nesta tela no MVP, porque não há escolha possível.
- Texto do card: "Escolha a aparência do RistoApp. O tema escuro e o automático chegam em breve."

### 4.2. Impressora e dispositivo

- **Card "Impressão de etiquetas":**
  - descrição: "As etiquetas (60 × 40 mm) saem pela janela de impressão do navegador. O teste vale só para este aparelho.";
  - linha "Impressão pelo navegador", com a ajuda "Na janela de impressão, escolha a impressora de etiquetas e o tamanho 60 × 40 mm.", e o selo "Último teste: {hoje, HH:mm | dd/mm, HH:mm}". Sem teste: selo neutro "Nenhum teste neste aparelho";
  - botão "Imprimir etiqueta de teste": chama `useLabelPrint().print` com uma etiqueta de exemplo (nome do restaurante da sessão, "Etiqueta de teste", data e hora). O botão grava a hora no `localStorage` **ao abrir a janela**, porque o sistema não sabe se a impressora imprimiu (UI-09 D2);
  - nota "Falhas de impressão não alteram o estoque."
- **Chave do `localStorage`:** `ristoapp.settings.lastPrintTest` (ISO 8601). Leitura e escrita dentro de `try/catch`; sem acesso, a tela segue sem o selo. A chave é exportada no `constants.ts` do `settings`, para a página inicial (Settings 04) ler.
- **Card "Dispositivo operacional":**
  - descrição: "Aparelho compartilhado da cozinha, cadastrado pelo administrador.";
  - estado lido de `GET /api/v1/operational/device` pelo `deviceHttp` (`shared/api/device.ts`), que envia o cookie do aparelho:
    - `200` → "Pareado como {nome}", com o selo da situação;
    - `401` → "Este aparelho não é um dispositivo operacional", com a ajuda "Para usar como aparelho da cozinha, peça ao administrador um código de pareamento." e o botão "Parear este aparelho", que leva a `/dispositivo/parear` (Operational 08);
  - aviso "Como funciona": "No aparelho pareado, os cozinheiros se identificam pelo nome e confirmam com PIN as ações que alteram o estoque. Nenhuma conta fica aberta nele."

### 4.3. Dados da Empresa

- **Card "Identificação da empresa":**
  - CNPJ só leitura, com cadeado, o selo "Somente suporte" e a ajuda "Alteração realizada apenas pelo suporte.";
  - Razão Social ("Obrigatória. Até 200 caracteres.");
  - Nome Fantasia ("Opcional. Até 150 caracteres. Se ficar vazio, exibiremos a Razão Social.");
  - Telefone comercial (máscara `PHONE_MASK`, opcional).
- **Card "Endereço":**
  - CEP (máscara `#####-###`), Logradouro, Número, Complemento ("Opcional"), Bairro, Cidade e UF (`BaseSelect` com as 27 UFs);
  - "Motivo da alteração (opcional)", com a ajuda "Fica registrado no histórico junto com o valor anterior e o novo.";
  - botões "Histórico de alterações" (abre o diálogo da §4.5 com o histórico da empresa) e "Salvar alterações".
- **Endereço tudo ou nada:** todos os campos do endereço vazios → `address: null`. Preenchido pela metade → erro no primeiro campo vazio: "Preencha o endereço completo ou deixe todos os campos em branco."
- O envio vai para o `PATCH /settings/company`, com o formulário inteiro. Sucesso: "Dados atualizados com sucesso." Erros `422` nos campos (incluindo `address.zip_code` → CEP).
- O botão "Histórico de alterações" não aparece no Figma desta tela. Ele atende a decisão 35 (histórico visível ao admin) e usa o mesmo componente dos parâmetros.

### 4.4. Parâmetros Operacionais

- **Aviso de confirmação** (azul), só com `confirmed: false`: "Confirme os parâmetros do restaurante" / "Estes são os valores que o RistoApp usa hoje. Revise e salve para confirmá-los; até lá, eles continuam valendo."
- **Aviso fixo** (amarelo): "Cada registro usa a meta da sua época" / "As metas ficam guardadas com a data de início. Indicadores antigos seguem a meta vigente na época, e o markup novo vale só para fichas novas."
- **Cards** (`BaseDecimalInput` com sufixo):
  - Metas de CMV e margem: "CMV rentável abaixo de" e "Alerta de CMV acima de" (%), "Meta de margem acima de" e "Alerta de margem abaixo de" (%);
  - Markup padrão: "Markup para novas fichas", com a ajuda "Padrão atual: 2,80.";
  - Estoque crítico: "Crítico abaixo de", com o sufixo "% do mínimo";
  - Validade dos lotes: "Vence em breve" (horas) e "Vencido", travado em "Após a validade".
- "Motivo da alteração (opcional)", "Histórico de auditoria" (diálogo da §4.5 com o histórico de parâmetros) e o botão "Salvar alterações".
- O envio vai para o `PATCH /settings/parameters`, com o formulário inteiro. Sucesso: "Parâmetros salvos." O aviso de confirmação some.
- `422 INVALID_PARAMETER_RANGES` aparece no campo indicado. O schema zod da tela repete as faixas (Settings 01 §4.2), sem ser mais rígido que o backend.

### 4.5. Diálogo de histórico (`ChangeHistoryDialog`)

- Título "Histórico de auditoria" (parâmetros) ou "Histórico de alterações" (empresa).
- Subtítulo "Alterações registradas para {restaurante}."
- Tabela com Quem alterou, Data e hora, Campo, Anterior e Novo; uma linha por campo alterado. O motivo, quando houver, aparece abaixo das linhas daquela versão.
- Paginação (`BasePagination`) e botão "Fechar".
- Nomes dos campos em PT-BR (mapa no `constants.ts`; ex.: `default_markup` → "Markup padrão", `address.city` → "Cidade").
- Valores formatados: percentual com vírgula; CEP e telefone com máscara; vazio → "—".
- Uma versão sem campos alterados (a confirmação) aparece como uma linha "Parâmetros confirmados".

## 5. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `frontend/src/features/settings/views/{AppearanceView,StationView,CompanyView,ParametersView}.vue` | criar |
| `frontend/src/features/settings/components/{ThemeOptions,LabelTestCard,DeviceStatusCard,CompanyForm,ParametersForm,ChangeHistoryDialog}.vue` | criar |
| `frontend/src/features/settings/composables/{usePreferences,useDeviceStatus,useLastPrintTest,useCompany,useParameters,useChangeHistory}.ts` | criar |
| `frontend/src/features/settings/schemas/{preferences,company,parameters,history}.schema.ts` | criar |
| `frontend/src/features/settings/service.ts`, `constants.ts`, `route.ts`, `README.md` | alterar |
| `frontend/src/router.ts` | alterar (junta as rotas, se a composição exigir) |
| Testes das views, formulários, diálogo e composables; stories das quatro telas | criar |

## 6. Critérios de aceite

- [x] As quatro páginas nos grupos certos, com as abas da NAV-03; Dados da Empresa e Parâmetros só para o admin.
- [x] O teste de impressão abre a janela do navegador e atualiza o selo (o status da página inicial vem com a Settings 04, que lê `LAST_PRINT_TEST_KEY`).
- [x] O card do dispositivo mostra os dois estados conforme a resposta de `/operational/device`.
- [x] Empresa: endereço tudo ou nada; salvar grava e o histórico mostra a mudança.
- [x] Parâmetros: o primeiro salvamento confirma e some o aviso; o histórico lista as versões.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 7. Casos de teste

1. Aparência: Light selecionada; Dark e System desativadas com "Em breve".
2. Teste de impressão: chama `print` com a etiqueta de exemplo e grava a hora; o selo mostra "Último teste: hoje, HH:mm".
3. `localStorage` indisponível: a tela não quebra, e o selo mostra "Nenhum teste neste aparelho".
4. Dispositivo `200`: "Pareado como Tablet da cozinha"; `401`: texto de não pareado e o botão que leva a `/dispositivo/parear`.
5. Empresa: CNPJ sem campo editável; salvar envia o formulário inteiro com `trade_name: null` quando vazio.
6. Empresa: endereço pela metade bloqueia com a mensagem da §4.3; todo vazio envia `address: null`.
7. Empresa: `422` em `address.zip_code` aparece no campo CEP.
8. Parâmetros com `confirmed: false`: aviso azul; depois de salvar, o aviso some e aparece "Parâmetros salvos.".
9. Parâmetros: alerta de CMV menor que o limite rentável mostra o erro no campo "Alerta de CMV acima de".
10. Histórico: linhas com nomes de campo em PT-BR, valores formatados e motivo; a confirmação aparece como "Parâmetros confirmados".
11. Histórico paginado: trocar de página busca a página seguinte.
12. Estoquista e cozinheiro não acessam `/configuracoes/empresa` nem `/configuracoes/parametros` (guarda da NAV-03).

