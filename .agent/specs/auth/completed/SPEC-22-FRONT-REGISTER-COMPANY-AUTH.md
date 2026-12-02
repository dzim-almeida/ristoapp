# Auth 22 — Cadastro com busca pelo CNPJ, razão social e nome fantasia (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-02) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Auth 18 (corpo novo do cadastro), Auth 19 (`POST /auth/cnpj-lookup`), Auth 11 (tela de cadastro) |
| Bloqueia     | — (**vai no PR do backend**: sem ela, o cadastro quebra com a Auth 18) |
| Referência   | [acordo do `settings`](../../../docs/settings/ACORDO.md) decisões 17, 30, 31 e 41; Figma "Cadastro de Restaurante (Light) · v2 · CNPJ encontrado" (`1473:1190`) e "· consulta indisponível" (`1473:1409`), página "RistoApp - Board" |

> **Aprovação (2026-12-01):** escrita e aprovada na série de Configurações com as recomendações do agente (instrução do usuário: parar só em decisão importante).

> **Revisão 1 (2026-12-02, implementação):** contrato conferido no código mergeado da Auth 18 e da Auth 19 (`RegisterRequest`, `CnpjLookupOut`; erros aninhados chegam como `address.zip_code`).
> - **Busca.** O `useCnpjLookup` usa `watch` e `setTimeout` (400 ms, `CNPJ_LOOKUP_DEBOUNCE_MS` em `constants.ts`), sem vue-query (§6.2). O último CNPJ consultado guarda o resultado: voltar a ele não consulta de novo.
> - **Endereço recusado.** `RegisterFeedback` ganha `dropAddress`. Um `422` em `address.*` mostra o aviso geral mesmo quando outros campos também têm erro, para o endereço não sumir em silêncio.
> - **Tela.** `submit(values, address)` recebe o endereço como segundo argumento. A linha "Buscando os dados do CNPJ…" fica sempre na página (região `aria-live`) e só ganha margem com texto.
> - **Fidelidade.** Os avisos usam o `BaseAlert` (tons `success`, `warning` e `neutral`), maior que o aviso compacto de 12 px do frame (padrão do sistema). Ícone `Utensils` nos dois nomes, como no frame. Placeholders fictícios.
> - **Critério do navegador.** O cadastro completo contra o backend fica para a verificação final da série (roteiro §3).
> - **Fora da lista:** `constants.ts` (ordem dos campos e espera da busca), `service.test.ts` (corpo novo do cadastro).

---

## 1. Objetivo

Adaptar a tela de cadastro (Auth 11) ao corpo novo da Auth 18 e à busca da Auth 19:
- o bloco "Dados da empresa" começa pelo **CNPJ**;
- ao completar um CNPJ válido, a tela busca e preenche a **razão social** (obrigatória) e o **nome fantasia** (opcional), que o usuário pode editar;
- o endereço encontrado vai junto no cadastro e aparece como texto;
- falha ou demora da busca nunca impedem o cadastro.

## 2. Escopo

**Dentro do escopo**
- Schema do formulário: `cnpj`, `corporateName`, `tradeName` opcional; endereço guardado fora dos campos editáveis.
- `authService.lookupCnpj` e o composable `useCnpjLookup` (espera de 400 ms, como o `useEmailCheck` do `team`).
- Avisos do resultado da busca (§7).
- Corpo do `POST /auth/register` com `corporate_name`, `trade_name` e `address`.

**Fora do escopo**
- Editar o endereço no cadastro: fica para Configurações › Dados da Empresa (texto de ajuda do Figma).
- Telas de Configurações.

## 3. Inventário do Figma (`1473:1190`, `1473:1409`)

| Elemento | Texto exato | Observação |
|----------|-------------|------------|
| Subtítulo do bloco | "Digite o CNPJ: buscamos a razão social e o nome fantasia para você." | Substitui o anterior |
| Campo 1 | "Número do CNPJ" | Primeiro campo do bloco, largura total |
| Aviso "encontrado" (verde) | "Encontramos os dados deste CNPJ na Receita Federal. Confira e ajuste se precisar." | `BaseAlert` de sucesso |
| Aviso "indisponível" (amarelo) | "Não conseguimos consultar o CNPJ agora. Preencha os dados abaixo; isso não impede o cadastro." | `BaseAlert` de atenção |
| Campo 2 | "Razão social" | Obrigatório |
| Campo 3 | "Nome fantasia (opcional)" | |
| Ajuda (encontrado) | "Endereço encontrado: {logradouro}, {número} · {bairro} · {cidade}/{UF}. Você pode revisar depois em Configurações › Dados da Empresa." | Só com endereço |
| Ajuda (sem endereço) | "Sem nome fantasia, exibimos a razão social. O endereço pode ser informado depois em Configurações › Dados da Empresa." | |

Os rótulos aparecem em maiúsculas no Figma por estilo do `BaseField`, e não pelo texto.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/auth/schemas/register.schema.ts` | alterar | `corporateName`, `tradeName` opcional, ordem dos campos; `RegisterFormValues` |
| `frontend/src/features/auth/schemas/cnpj-lookup.schema.ts` | criar | Resposta da busca (zod) |
| `frontend/src/features/auth/service.ts` | alterar | `lookupCnpj(cnpj)` e o corpo novo de `register` |
| `frontend/src/features/auth/types.ts` | alterar | `RegisterPayload` com `corporate_name`, `trade_name`, `address`; `CnpjLookupResult` |
| `frontend/src/features/auth/composables/useCnpjLookup.ts` | criar | §6.2 |
| `frontend/src/features/auth/composables/useRegister.ts` | alterar | `toPayload`, `API_TO_FORM` (`corporate_name` → `corporateName`; `address.*` → alerta geral) |
| `frontend/src/features/auth/components/RegisterForm.vue` | alterar | Bloco "Dados da empresa" (§3) |
| `frontend/src/features/auth/README.md` | alterar | Linhas novas |
| Testes: `register.schema.test.ts`, `useRegister.test.ts`, `RegisterForm.test.ts`, `useCnpjLookup.test.ts` (novo), `service.test.ts` | alterar/criar | §11 |
| `frontend/src/features/auth/components/RegisterForm.stories.ts` | alterar | Estados encontrado, indisponível e não encontrado |

## 5. Contrato consumido

- `POST /api/v1/auth/cnpj-lookup` `{ cnpj }` → `{ status, corporate_name, trade_name, address }` (Auth 19 §4).
- `POST /api/v1/auth/register` com `corporate_name`, `trade_name` (ou `null`), `cnpj` e `address` (ou `null`) (Auth 18 §4.1).

## 6. Especificação técnica

### 6.1. Schema

```ts
corporateName: z.string().trim()
  .min(2, 'Informe a razão social.')
  .max(200, 'A razão social pode ter no máximo 200 caracteres.'),
tradeName: z.string().trim()
  .max(150, 'O nome fantasia pode ter no máximo 150 caracteres.')
  .refine((v) => v === '' || v.length >= 2, 'O nome fantasia precisa ter pelo menos 2 caracteres.'),
```

O endereço não é campo do formulário. Fica num `ref` do componente (`foundAddress`), preenchido só pela busca.

### 6.2. `useCnpjLookup(cnpj: Ref<string>)`

- Dispara 400 ms depois da última digitação, quando o CNPJ normalizado é válido (`isValidCnpj`) e diferente do último consultado.
- Estado: `idle | loading | found | not_found | not_supported | unavailable`. Erro de rede ou `5xx` da própria rota vira `unavailable`.
- Resposta atrasada de um CNPJ antigo é descartada (compara com o valor atual).
- Não usa o cache do vue-query para o resultado: é uma consulta de formulário, como o `check-email`.

### 6.3. Preenchimento

- No resultado `found`, a tela preenche `corporateName` e `tradeName` **só se** o campo estiver vazio ou ainda igual ao valor preenchido pela busca anterior. O que a pessoa digitou nunca é sobrescrito.
- `trade_name` `null` deixa o nome fantasia como está.
- `foundAddress` recebe o `address` (ou `null`). Mudar o CNPJ limpa o `foundAddress` e o aviso até a nova busca.

### 6.4. Envio

```ts
corporate_name: values.corporateName.trim(),
trade_name: values.tradeName.trim() || null,
cnpj: normalizeCnpj(values.cnpj),
address: foundAddress.value,  // the lookup's address, or null
```

## 7. Ações e erros

| Situação | Tela |
|----------|------|
| Busca `loading` | Texto "Buscando os dados do CNPJ…" abaixo do campo, com `aria-live="polite"`. Os campos continuam editáveis |
| `found` | Aviso verde (§3); preenchimento (§6.3); ajuda com o endereço quando houver |
| `not_found` | Aviso neutro "Não encontramos este CNPJ na Receita Federal. Confira o número ou preencha os dados abaixo." |
| `not_supported` | Sem aviso: preenchimento manual (CNPJ alfanumérico) |
| `unavailable` | Aviso amarelo (§3) |
| `422` em `corporate_name` | Erro no campo "Razão social" |
| `422` em `address.*` | Alerta geral "Não foi possível usar o endereço encontrado. Você pode informá-lo depois em Configurações." e reenvio sem endereço, a pedido do usuário (botão "Concluir cadastro" de novo) |
| Demais erros | Como hoje (Auth 11) |

## 8. Decisões desta spec

- **D1. Endereço não editável no cadastro.** Mantém o cadastro curto. O admin revisa depois (Figma).
- **D2. Nunca sobrescrever o que foi digitado** (§6.3).
- **D3. Busca não bloqueia o envio.** O botão "Concluir cadastro" fica ativo durante a busca. Se a pessoa enviar antes da resposta, o cadastro vai com o que está na tela.

## 9. Ajustes em outras specs

- **Auth 11 (concluída):** nota de revisão. Ordem e campos do bloco "Dados da empresa".

## 10. Critérios de aceite

- [ ] (verificação final da série) Cadastro completo funciona contra o backend com a Auth 18 e a Auth 19 (verificação no navegador, skill `verify`, ao fim da série).
- [x] Os quatro estados da busca aparecem conforme o §7.
- [x] O que foi digitado não é sobrescrito pela busca.
- [x] `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` passando.

## 11. Casos de teste

**`register.schema.test.ts`**
1. Razão social vazia: "Informe a razão social."; com 201 caracteres: erro de tamanho.
2. Nome fantasia vazio é aceito; com 1 caractere: "O nome fantasia precisa ter pelo menos 2 caracteres.".

**`useCnpjLookup.test.ts`**
3. CNPJ incompleto não consulta; ao completar um CNPJ válido, consulta uma vez depois de 400 ms.
4. Resposta de um CNPJ antigo chegando depois da nova digitação é descartada.
5. Erro de rede vira `unavailable`.

**`RegisterForm.test.ts`**
6. `found`: preenche razão social e nome fantasia, mostra o aviso verde e a ajuda com o endereço.
7. `found` depois de a pessoa digitar a razão social: a razão social não muda.
8. `unavailable`: aviso amarelo, campos vazios e editáveis, envio permitido.
9. `not_found`: aviso neutro.
10. Mudar o CNPJ depois de `found`: limpa o aviso e o endereço.

**`useRegister.test.ts`**
11. Corpo enviado com `corporate_name`, `trade_name` `null` quando vazio, `cnpj` sem máscara e o `address` da busca.
12. `422` em `corporate_name` aparece no campo "Razão social".
