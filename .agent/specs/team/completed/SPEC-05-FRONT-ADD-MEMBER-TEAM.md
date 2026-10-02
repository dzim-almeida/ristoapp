# Team 05 — Cadastro de membro e senha provisória na tela

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-02) — revisão 3 |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Team 02 (cadastro), Team 03 (nova senha), Team 04 (tela de equipe), UI-04 (componentes), Auth 15 (o membro criado consegue entrar) |
| Bloqueia     | — (fecha a série do `team`) |
| Referência   | [ADR-001](../../../docs/team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md); [acordo do `team`](../../../docs/team/claude/MEMORY.md) decisões 6, 7, 15, 16, 22, 26, 28 e §3.1; Figma "Cadastro de Membro da Equipe (Light)" (`225-458`) e "Modal de Senha Provisória (Light)" (`225-762`), [`LINKS.md`](../../../docs/team/figma/LINKS.md) |

> **Revisão 3 (2026-10-02) — exemplos nos campos (pedido do usuário):** placeholders fictícios, sem dados de ninguém real: e-mail `rafael.souza@seurestaurante.com`, nome `Ex: Rafael Souza`, telefone `(11) 91234-5678`. Usam o mesmo restaurante de exemplo do cadastro de restaurante (Spec 11, Revisão 6, no `feat/auth`: dona `Helena Martins`, `helena@seurestaurante.com`): domínio `@seurestaurante.com`, o do Figma; aqui o e-mail é `nome.sobrenome`, porque o campo ocupa a linha inteira.

> **Revisão 2 (2026-10-01) — achado da verificação ponta a ponta resolvido (decisão do usuário):** o refresh depois de "Gerar nova senha provisória" (Revisão 1, item 16) foi corrigido na [Spec 06, Revisão 5](../../auth/completed/SPEC-06-REFRESH-AUTH.md): agora responde `401 SESSION_INVALID` na hora, sem alarme. Conferido de novo no `docker compose`: refresh logo depois da nova senha → `401`, nenhum `refresh_token_reuse_detected` no log, login com a nova senha provisória → `next_step = change_password`.

> **Revisão 1 (2026-10-01) — implementação:** (1) **`refDebounced` do `@vueuse/core`** (decisão do usuário, a mesma da Team 04), em vez do utilitário próprio da §8. (2) **Erro do `check-email` no campo:** o validador do TanStack Form só roda em eventos do campo e não rodaria de novo quando a resposta chega; o `useEmailCheck` devolve `error`/`blocked`, o `fieldError` do formulário mostra o erro assim que a resposta chega (não é erro de digitação), e o envio é barrado no `onSubmit` com foco no e-mail. No envio inválido, o e-mail bloqueado conta como o primeiro campo inválido (ordem da tela). (3) **Estado `idle` enquanto o e-mail no campo é diferente do último conferido:** a resposta do e-mail anterior nunca aparece nem bloqueia o e-mail corrigido. (4) **Invalidação com `refetchType: 'none'`** depois do cadastro: a lista recarrega quando monta de novo, e o `check-email` da própria página não vira "já faz parte da equipe" atrás do diálogo. (5) **`AddMemberFormValues = z.input`:** o `refine` do cargo estreita a saída para não nulo, mas o formulário começa com `null`. (6) **Dicas abaixo do campo**, como no Figma (225:589), num `p` ligado ao campo por `aria-describedby`; o `hint` do `BaseField` fica à direita do rótulo e não caberia na meia coluna. (7) **Título da página como nome do formulário** (`aria-labelledby="add-member-title"` no `h1`): o `BaseSectionHeader` não aceita `id` no título. O grupo de cargos usa `legend` (nome acessível), e o erro do cargo repete o visual do `BaseField` (ícone e texto), ligado por `aria-describedby`. Os asteriscos vermelhos do Figma não aparecem, como nos outros formulários (`required` só para leitor de tela). (8) **Senha fora da mutação:** no `useMemberActions`, o trabalho da nova senha grava o resultado direto no `issued`; a mutação compartilhada passa a ter `gcTime: 0`. No cadastro, `gcTime: 0` + `reset()`, e o teste espera o ciclo do coletor para conferir o cache vazio. (9) **Saída da página com a senha na tela:** `onBeforeRouteLeave` na `AddMemberView` **e na `TeamView`** (diálogo da nova senha), com as saídas liberadas em `PASSWORD_SAFE_EXITS` (`login`, `logout`, `forbidden`), que descartam a senha. (10) **Diálogo:** guarda o último nome e e-mail enquanto fecha (a view limpa o membro junto com a senha e o texto virava "para  ()" na animação de saída); senha em `text-xl` (20 px do Figma, não `text-2xl`); o painel só existe com `open`. (11) **Aviso da lista:** `readTeamNotice` em `add-member.schema.ts`, lido uma vez pela `TeamView` e removido do `history.state`; o `useMemberActions` ganha `announce`. (12) **`FORBIDDEN_ROLE` no cadastro:** mesma lógica da Team 04 §10.4, repetida no `useAddMember` (segunda ocorrência; extrair na terceira). (13) **Breadcrumb:** o `useNavigation` já usa o `path` do registro sem nome; o ajuste da §12 na UI-03 não foi necessário. (14) **Stories** `Team/AddMemberView` (respostas do `check-email` no cache: `fernanda.santos@exemplo.com` elegível, `marcos.silva@ristoapp.com` já da equipe) e `Team/TemporaryPasswordDialog` (`Created`, `Reset`); as stories registram no router do Storybook as rotas que usam. Axe sem violações: página vazia, com o aviso verde, com o e-mail bloqueado e o cargo faltando, e no diálogo (foco em "Copiar Senha"). (15) **Testes:** 01–06 em `schemas/add-member.schema.test.ts`; 07–10, 12–14 em `composables/useEmailCheck.test.ts`; 15–22 em `composables/useAddMember.test.ts`; 23–30 em `components/TemporaryPasswordDialog.test.ts`; 11–14, 17, 19, 20, 33 e 34 na tela em `views/AddMemberView.test.ts`; 31 e 32 em `route.test.ts`; 35 e a nova senha na tela em `views/TeamView.test.ts`; 36 em `components/components.test.ts`; 37–40 em `composables/useMemberActions.test.ts`. (16) **Verificação ponta a ponta** (§4 do roteiro, `docker compose up`, banco local): os oito fluxos passaram. Achado no fluxo 5, fora desta spec: depois da nova senha, o refresh do funcionário responde `409 REFRESH_RACE` por 30 s e, depois, `401` com o alarme `refresh_token_reuse_detected` (falso); proposta ao usuário.

---

## 1. Objetivo

Fechar o fluxo do `team` na tela:

1. O botão **"Adicionar Membro"** da tela de equipe leva à página **"Cadastrar Novo Membro"** (`/configuracoes/equipe/novo`).
2. Enquanto o admin digita o e-mail, a tela confere se ele pode ser usado (`check-email`).
3. Ao salvar, o diálogo **"Senha Provisória Gerada"** mostra a senha uma única vez, com o botão de copiar.
4. A ação **"Gerar nova senha provisória"** do menu da tabela usa o mesmo diálogo.

## 2. Escopo

**Dentro do escopo**
- Rota e página de cadastro, formulário, `check-email` com espera, envio e erros.
- `TemporaryPasswordDialog`, usado pelo cadastro e pela nova senha.
- Item "Gerar nova senha provisória" no menu da Team 04, com confirmação.
- Botão "Adicionar Membro" no cabeçalho da Team 04.

**Fora do escopo**
- Envio da senha ao funcionário por e-mail ou WhatsApp: o admin repassa (ADR-001).
- Aviso ao funcionário quando o admin gera uma nova senha ([preocupações operacionais](../../../docs/team/PREOCUPACOES-OPERACIONAIS.md) §4.2, pendente).
- Cadastro sem e-mail ou por PIN (preocupações §1 e §2).
- Sobras do Figma do modal (decisão 28): busca "Buscar itens ou lotes", impressora, legenda "Badge Verde", selo "Nova Admissão".

---

## 3. Inventário: o que o Figma mostra

| Elemento | Nesta spec |
|----------|------------|
| Breadcrumb "Início › Configurações › Equipe › Novo Membro" | Rota aninhada em Equipe (§5) |
| "Voltar para Equipe" | `BaseButton variant="secondary" size="sm"` com `ArrowLeft`, para a lista |
| Título "Cadastrar Novo Membro" e subtítulo | `h1` e parágrafo |
| Seção "Dados do Colaborador" | `BaseSectionHeader` com `UserRound` |
| E-mail com ícone de verificação à direita e aviso verde | `BaseInput` + estado do `check-email` (§8) |
| Nome Completo e Telefone / WhatsApp (Opcional), com dicas | `BaseField` com `hint` |
| "Cargo / Nível de Permissão" com "Selecione uma função" | `BaseSectionHeader` com `Shield` + `BaseOptionCardGroup` |
| Quadro "GERAÇÃO DE SENHA PROVISÓRIA" com selo "Segurança Obrigatória" | `BaseAlert tone="danger"` com `Lock` e selo no slot `badge` |
| "Cancelar" e "Criar e Gerar Senha Provisória" | Rodapé do cartão |
| Diálogo "Senha Provisória Gerada" | `TemporaryPasswordDialog` (§9) |

Medidas finas pelo Figma MCP na implementação, como nas outras telas.

---

## 4. Estrutura de arquivos

```
frontend/src/features/team/
├── route.ts                              # ALTERAR — Equipe vira rota com filhas: lista e "novo" (§5)
├── service.ts                            # ALTERAR — checkEmail, createMember, resetPassword
├── types.ts                              # ALTERAR — EmailAvailability, IssuedPassword, AddMemberPayload
├── constants.ts                          # ALTERAR — tempos e textos (§8, §9)
├── schemas/
│   ├── member.schema.ts                  # ALTERAR — emailCheckSchema, issuedPasswordSchema
│   └── add-member.schema.ts              # CRIAR — formulário
├── composables/
│   ├── useEmailCheck.ts                  # CRIAR
│   ├── useAddMember.ts                   # CRIAR
│   └── useMemberActions.ts               # ALTERAR — ação reset-password (§10)
├── components/
│   ├── role-presentation.ts              # ALTERAR — descrições dos cargos (§7.2)
│   ├── AddMemberForm.vue                 # CRIAR
│   ├── EmailCheckStatus.vue              # CRIAR — ícone e aviso abaixo do e-mail
│   ├── TemporaryPasswordDialog.vue       # CRIAR
│   └── MemberActionsMenu.vue             # ALTERAR — "Gerar nova senha provisória"
└── views/
    ├── TeamView.vue                      # ALTERAR — botão "Adicionar Membro" e aviso vindo do cadastro
    └── AddMemberView.vue                 # CRIAR
```

---

## 5. Rota

```ts
// features/team/route.ts
export const teamRoutes: RouteRecordRaw[] = [
  {
    path: 'equipe',
    meta: { title: 'Equipe' },
    children: [
      { path: '', name: 'equipe', component: () => import('./views/TeamView.vue') },
      {
        path: 'novo',
        name: 'equipe-novo',
        component: () => import('./views/AddMemberView.vue'),
        meta: { title: 'Novo Membro' },
      },
    ],
  },
]
```

- **Rota aninhada** para o breadcrumb sair das rotas (UI-03 R1): "Início › Configurações › Equipe › Novo Membro", com "Equipe" levando à lista. O nome `equipe` passa para a filha vazia, para nenhuma navegação da Team 04 mudar; o registro pai fica sem nome (o Vue Router avisa quando um pai com nome tem filha de caminho vazio).
- **`roles: ['admin']`** vem de Configurações (Team 04 §5.1).
- Breadcrumb: o item intermediário "Equipe" não tem `name`, então o link usa o `path` resolvido do registro (`/configuracoes/equipe`). **Conferir no `use-navigation.ts`** na implementação; se ele só monta links por `name`, entra o ajuste da §12.
- **Página, e não diálogo**, porque o Figma é uma página: o link pode ser aberto em outra aba e o "Voltar" do navegador funciona.

---

## 6. Contrato consumido

| Rota | Uso | Spec |
|------|-----|------|
| `POST /team/members/check-email` | Conferência do e-mail ao digitar | Team 02 §4.1 |
| `POST /team/members` | Cadastro | Team 02 §4.2 |
| `POST /team/members/{id}/temporary-password` | Nova senha provisória | Team 03 §4.1, §6.4 |

```ts
// schemas/member.schema.ts — complemento
export const emailCheckSchema = z.object({
  status: z.enum(['available', 'already_member', 'email_in_use']),
})

export const issuedPasswordSchema = z.object({
  member: teamMemberSchema,
  temporary_password: z.string().min(8).max(128),
})
```

- **A senha passa pelo zod e por nenhum outro lugar:** o service devolve o objeto validado ao composable, e dali ela vai direto para o diálogo (§9.2). Se a resposta vier fora do contrato, o `ZodError` vira `INVALID_RESPONSE`, e o log de desenvolvimento da Spec 09 imprime só os `issues`. **Conferir** que nenhum `issue` traz o valor recebido (`z.string()` não inclui o valor na mensagem; um `refine` personalizado incluiria). Nenhum schema desta spec usa `refine` sobre a senha.

---

## 7. Formulário

### 7.1. Schema — `schemas/add-member.schema.ts`

```ts
export const addMemberFormSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, 'Informe o e-mail do colaborador.')
    .max(255, 'O e-mail pode ter no máximo 255 caracteres.')
    .pipe(z.email({ pattern: z.regexes.unicodeEmail, error: 'Informe um e-mail válido.' })),
  name: z
    .string()
    .trim()
    .min(3, 'Informe o nome completo.')
    .max(150, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z
    .string()
    .refine((v) => v.trim() === '' || isValidPhone(normalizePhone(v)), 'Telefone inválido. Informe DDD e número.'),
  role: memberRoleSchema.nullable().refine((v) => v !== null, 'Escolha o cargo do colaborador.'),
})

export type AddMemberFormValues = z.infer<typeof addMemberFormSchema>

export const addMemberFormDefaults: AddMemberFormValues = { email: '', name: '', phone: '', role: null }
```

- E-mail com as regras do cadastro de restaurante (Spec 11 §5), nome com as do "Editar dados" (Team 04 §7.3), telefone opcional.
- **Cargo sem valor inicial:** o admin escolhe de propósito. Um padrão "Cozinheiro" pré-marcado facilitaria cadastrar alguém com o cargo errado; um padrão "Administrador" seria pior.
- Envio: `{ email: trim, name: trim, phone: normalizePhone || null, role }`.

### 7.2. Campos — `AddMemberForm.vue`

Mesmo padrão TanStack Form das Specs 10 e 11 (Revisão 3).

| Rótulo | Componente | Detalhe |
|--------|------------|---------|
| E-mail Corporativo ou Pessoal * | `BaseInput type="email"` | Ícone `Mail`, `inputmode="email"`, `autocapitalize="none"`, `spellcheck="false"`, `autocomplete="off"`, status do `check-email` no slot `trailing` e abaixo do campo (§8) |
| Nome Completo * | `BaseInput` | `autocapitalize="words"`, `autocomplete="off"`, dica "Insira o nome oficial para identificação no sistema e relatórios." |
| Telefone / WhatsApp (Opcional) | `BaseInput type="tel"` | Ícone `Phone`, `PHONE_MASK`, `autocomplete="off"`, dica "Para notificações operacionais e suporte via WhatsApp." |
| Cargo / Nível de Permissão * | `BaseOptionCardGroup` (3 colunas) | `required`; opções da tabela abaixo |

| Cargo | Ícone | Tom | Descrição (do Figma) |
|-------|-------|-----|----------------------|
| Administrador | `Shield` | `brand` | "Acesso irrestrito a relatórios fiscais, estoque, compras e gestão de equipe." |
| Estoquista | `Boxes` | `violet` | "Acesso a entradas, saídas, contagem cíclica e valoração de inventário." |
| Cozinheiro | `ChefHat` | `amber` | "Acesso a fichas técnicas, fracionamento e baixa de insumos em tempo real." |

- **`autocomplete="off"` em tudo:** o navegador sugeriria os dados **do próprio admin** (nome, e-mail, telefone) ao cadastrar outra pessoa.
- As descrições vão para o `role-presentation.ts`, junto com rótulo, ícone e tom (Team 04 §9.5). Descrevem o que cada cargo **vai** fazer; hoje só "Administrador" tem tela própria. Ficam como estão, aprovadas pelo Figma.
- **Ordem do Figma:** e-mail primeiro. Assim o admin descobre que o e-mail já existe antes de preencher o resto.

### 7.3. Estrutura

```
AddMemberView
  BaseButton secondary sm ArrowLeft "Voltar para Equipe"
  h1 "Cadastrar Novo Membro"
  p "Associe um colaborador para conceder acessos na unidade atual."
  <form novalidate aria-labelledby="add-member-title">
    BaseCard size="lg"
      BaseAlert tone="danger" live          ← só com erro geral
      BaseSectionHeader UserRound h2#add-member-title "Dados do Colaborador"
      E-mail + EmailCheckStatus
      Nome Completo | Telefone
      BaseSectionHeader Shield h2 "Cargo / Nível de Permissão" *  #aside "Selecione uma função"
      BaseOptionCardGroup
      BaseAlert tone="danger" :icon="Lock" title="Geração de senha provisória"
        #badge BaseBadge tone="danger" size="sm" "Segurança Obrigatória"
        "Ao concluir o cadastro, uma chave temporária confidencial será emitida para o primeiro
         acesso do colaborador. No primeiro login, a redefinição de credenciais será obrigatória."
      Rodapé: BaseButton secondary "Cancelar" | BaseButton primary UserPlus "Criar e Gerar Senha Provisória"
  </form>
  TemporaryPasswordDialog
```

- O quadro da senha não é erro: usa o tom `danger` porque é o visual do Figma (fundo vermelho suave) e o `BaseAlert` não tem outro tom avermelhado. Não tem `live`, porque está sempre na tela.
- "Cancelar" e "Voltar para Equipe" voltam à lista sem confirmação: o que se perde é só o que foi digitado.
- Abaixo de 768 px, nome e telefone empilham e os cartões de cargo ficam em uma coluna (UI-04 §10.6).

---

## 8. Conferência do e-mail — `useEmailCheck`

```ts
export function useEmailCheck(email: Ref<string>) {
  const debounced = refDebounced(normalized(email), EMAIL_CHECK_DEBOUNCE_MS)   // 400 ms
  const enabled = computed(() => isCheckableEmail(debounced.value))
  const query = useQuery({
    queryKey: computed(() => ['team', 'email-check', debounced.value] as const),
    queryFn: ({ signal }) => teamService.checkEmail(debounced.value, { signal }),
    enabled,
    staleTime: 30_000,
    retry: false,
  })
  // state: 'idle' | 'checking' | 'available' | 'already_member' | 'email_in_use' | 'unknown'
}
```

- **Quando consulta:** 400 ms depois da última tecla, só se o e-mail passa no schema do campo. Com e-mail vazio ou incompleto, nada é enviado.
- **Respostas atrasadas:** a chave muda a cada e-mail, e o `signal` cancela a requisição anterior. Uma resposta antiga nunca aparece para o e-mail novo.
- O e-mail vai **no corpo** do `POST` (decisão 7). Na chave do cache ele fica só na memória, e o `clearSession()` limpa no logout.
- `refDebounced` é um utilitário de poucas linhas no próprio composable; a spec não adiciona dependência.

| Estado | Ícone no campo | Abaixo do campo | Envio |
|--------|----------------|-----------------|-------|
| `idle` | — | — | Validação normal |
| `checking` | `BaseSpinner` pequeno, com texto oculto "Verificando e-mail" | — | Permitido (o backend confere de novo) |
| `available` | `CircleCheck` verde | `BaseAlert tone="success"`: "**Novo usuário elegível:** Será gerado um primeiro acesso com credencial provisória exclusiva." | Permitido |
| `already_member` | `CircleAlert` vermelho | Erro do campo: "Este e-mail já faz parte da sua equipe." | **Bloqueado** |
| `email_in_use` | `CircleAlert` vermelho | Erro do campo: "Este e-mail já está em uso no RistoApp." | **Bloqueado** |
| `unknown` (rede, `5xx`) | — | Dica discreta: "Não foi possível verificar o e-mail agora. Ele será conferido ao salvar." | Permitido |

- Os dois erros entram como **erro do campo** (validador assíncrono do TanStack Form que lê o estado do composable), para seguirem as regras de exibição e de foco do formulário. O aviso verde e a dica do `unknown` são informação, não erro.
- O aviso verde fica numa região `aria-live="polite"`: quem usa leitor de tela fica sabendo do resultado sem sair do campo.
- **O backend continua sendo a autoridade** (acordo §3.1): o `POST` confere de novo e pode responder `409` mesmo depois de um `available` (outro cadastro terminou um instante antes).

---

## 9. Senha provisória

### 9.1. Envio — `useAddMember`

```ts
export function useAddMember() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: teamService.createMember, gcTime: 0 })
  const issued = shallowRef<IssuedPassword | null>(null)

  async function submit(values: AddMemberFormValues): Promise<AddMemberFeedback | null> {
    try {
      issued.value = await mutation.mutateAsync(toPayload(values))
      void queryClient.invalidateQueries({ queryKey: teamKeys.all })
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()                 // a senha não fica no cache do vue-query (decisão 26)
    }
  }

  async function finish(): Promise<void> {
    const name = issued.value?.member.name
    issued.value = null                // descarta a senha
    await router.replace({ name: 'equipe', state: { teamNotice: `Cadastro de ${name} concluído. No primeiro acesso, será pedida uma senha nova.` } })
  }

  return { submit, finish, issued, isPending }
}
```

| Erro | Onde aparece |
|------|--------------|
| `409 MEMBER_ALREADY_EXISTS`, `409 EMAIL_ALREADY_REGISTERED` | Abaixo do e-mail (`field = "email"`), foco no e-mail |
| `422 VALIDATION_ERROR` | Abaixo de cada campo (`email`, `name`, `phone`, `role`), foco no primeiro |
| `403 FORBIDDEN_ROLE` | Igual à Team 04 §10.4: renova a sessão e vai para "Acesso negado" se o cargo mudou |
| Rede, `5xx`, `INVALID_RESPONSE` | Alerta acima do formulário; os campos são mantidos |

- **Rede caiu depois de o backend gravar:** o membro existe, mas a senha se perdeu. O próximo envio responde `409 MEMBER_ALREADY_EXISTS`; a mensagem do campo ganha o complemento "Se você acabou de cadastrá-lo, gere uma nova senha provisória pela lista da equipe." Nenhum caso deixa o funcionário sem como entrar.
- O botão de envio fica em `loading` e bloqueado durante o envio: um duplo clique não cria dois pedidos.
- **Aviso na lista:** a `TeamView` lê o `teamNotice` do estado do histórico com o mesmo cuidado do login (Auth 15 §7.3): validado com zod (texto de até 300 caracteres), mostrado no aviso de sucesso da Team 04 §10.3 e removido do histórico depois de lido.
- O aviso é escrito sem gênero ("Cadastro de {nome} concluído"), porque o sistema não sabe o gênero do colaborador.

### 9.2. Diálogo — `TemporaryPasswordDialog.vue`

| Prop | Tipo | Descrição |
|------|------|-----------|
| `open` | `boolean` | Aberto com uma senha em mãos |
| `variant` | `'created' \| 'reset'` | Muda o texto de apresentação |
| `name`, `email` | `string` | Do `member` da resposta |
| `password` | `string` | A senha |

| Evento | Quando |
|--------|--------|
| `finish` | "Concluir e Fechar" |

`BaseDialog` `size="md"`, ícone `Lock` em tom `brand`, título "Senha Provisória Gerada", **`dismissible = false`**.

```
Texto (created): "Credencial emitida com sucesso para {nome} ({email})."
Texto (reset):   "Nova credencial emitida para {nome} ({email}). A senha anterior deixou de funcionar."

Painel escuro (bg-secret, rounded-xl)
  rótulo "SENHA TEMPORÁRIA" (text-xs uppercase, slate-300)
  senha em fonte mono, text-secret-text, text-2xl, tracking-wider, select-all
  BaseCopyButton variant="on-dark" label="Copiar Senha" :value="password"

p "Válida por 7 dias. No primeiro acesso, o colaborador cria uma senha nova."

BaseAlert tone="danger" title="Atenção crítica:"
  "Esta senha temporária não poderá ser visualizada novamente após o fechamento desta janela.
   Certifique-se de encaminhá-la para o colaborador antes de concluir."

#footer BaseButton primary Check "Concluir e Fechar"  → emite finish
```

- **Sem X, sem `Esc`, sem clique fora** (`dismissible = false`): fechar sem querer perde a senha. É a única divergência do Figma, que mostra um X (D2).
- **Foco inicial no "Copiar Senha"** (UI-04 D6): a ação mais provável. "Concluir e Fechar" vem depois na ordem do `Tab`.
- **Cópia manual:** a senha tem `select-all`: um clique seleciona tudo. Se a Clipboard API falhar (`error` do `BaseCopyButton`), a mensagem do botão já orienta e a senha continua visível para copiar à mão (UI-04 §10.8).
- **Senha legível em voz alta:** o leitor de tela lê a senha caractere por caractere (`aria-label` com os caracteres separados por espaço num `<span class="sr-only">`, e o texto visual com `aria-hidden`). Sem isso, "K7QM-9XRT-4HWZ" vira uma palavra impronunciável.
- Os 7 dias vêm de `TEMPORARY_PASSWORD_VALID_DAYS = 7` no `constants.ts`, espelho do `TEMPORARY_PASSWORD_TTL_DAYS` do backend (Auth 13 §5).

### 9.3. Onde a senha pode estar (decisão 26)

| Lugar | Senha |
|-------|-------|
| `shallowRef` do composable, enquanto o diálogo está aberto | Sim |
| Prop do diálogo e o DOM do painel | Sim, só enquanto aberto |
| Cache do vue-query | Não (`gcTime: 0` + `reset()`) |
| Pinia, `localStorage`, `sessionStorage`, URL, `history.state` | Não |
| Logs, mensagens de erro, Sentry, analytics | Não |
| `notice` da lista | Não (só o nome) |

- **Ao concluir**, a ref vira `null` e o diálogo desmonta o painel.
- **Sair da página com o diálogo aberto** (botão "Voltar" do navegador, atalho de teclado): um `onBeforeRouteLeave` cancela a navegação enquanto há senha na tela, para o admin não a perder sem querer. Exceções: navegação para `login`, `logout` ou `forbidden` (sessão caiu ou o cargo mudou), que sempre passam e descartam a senha.
- **Fechar a aba ou recarregar:** a senha se perde, como esperado; o admin gera outra pela lista. Sem `beforeunload`, que os navegadores tratam de forma inconsistente.

---

## 10. "Gerar nova senha provisória" na lista

Complemento da Team 04 §9.6 e §10.

| Item do menu | Quando aparece | Efeito |
|--------------|----------------|--------|
| Gerar nova senha provisória (`KeyRound`) | Qualquer membro, menos a própria linha (decisão 15) | Confirmação, depois o diálogo da senha |

Fica entre "Editar dados" e a seção de cargo. Vale para ativos, pendentes e **inativos**: o backend permite (Team 03 §6.4), e gerar a senha antes de reativar ajuda quando o funcionário voltar.

**Confirmação** (`BaseConfirmDialog`, tom `danger`):

| Título | Texto | Botão |
|--------|-------|-------|
| "Gerar nova senha provisória para {nome}?" | "A senha atual deixa de funcionar e {nome} sai do sistema em todos os aparelhos. No próximo acesso, será preciso criar uma senha nova." | "Gerar senha" |

- **Fluxo:** confirmar → `POST …/temporary-password` → o diálogo de confirmação fecha e o `TemporaryPasswordDialog` abre com `variant="reset"`. "Concluir e Fechar" descarta a senha e mostra o aviso "Nova senha provisória de {nome} emitida."
- O `useMemberActions` ganha a ação `{ kind: 'reset-password' }`, com a mesma proteção da §9.3 (`gcTime: 0`, `reset()`, ref descartada).
- Erros: os da Team 04 §10.4 (`404`, `403 CANNOT_MODIFY_SELF`, `FORBIDDEN_ROLE`, rede).
- **Membro inativo com nova senha** continua inativo: o login dele responde `ACCOUNT_DISABLED`/`NO_ACTIVE_COMPANY` até ser reativado. A confirmação acrescenta, para inativos: "O acesso continua desativado até você reativá-lo."

### 10.1. Botão "Adicionar Membro" — `TeamView.vue`

`BaseButton` primário com `UserPlus`, "Adicionar Membro", no slot de ações do cabeçalho (Team 04 §9.1), via `RouterLink custom` para `{ name: 'equipe-novo' }` (mesmo padrão da NAV-01 §10.4). No celular, ocupa a largura toda abaixo do subtítulo.

---

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Cadastro em página própria (`/configuracoes/equipe/novo`) | É o que o Figma desenha; "Voltar" e nova aba funcionam |
| D2 | Diálogo da senha sem X, sem `Esc` e sem clique fora | Fechar sem querer perderia a senha; diverge do Figma |
| D3 | Cargo sem valor inicial | Evita cadastrar com o cargo errado por descuido |
| D4 | `check-email` 400 ms depois da última tecla, só com e-mail válido, cancelando a anterior | Menos requisições e nenhuma resposta fora de ordem |
| D5 | Falha do `check-email` não bloqueia o envio | O backend confere de novo; a rede instável não trava o cadastro |
| D6 | Navegação bloqueada com a senha na tela, menos para login, logout e acesso negado | Protege a senha sem prender quem perdeu a sessão |
| D7 | Nova senha disponível também para inativos | O backend permite; prepara a volta do funcionário |
| D8 | `autocomplete="off"` nos campos do colaborador | O navegador sugeriria os dados do admin |

---

## 12. Ajustes em outras specs

- **Team 04** — "> **Revisão (data) — Team 05:** `teamRoutes` passa a ter a rota pai `equipe` (sem nome) com as filhas `''` (`name: 'equipe'`) e `novo` (`name: 'equipe-novo'`); o menu ganha "Gerar nova senha provisória"; o cabeçalho ganha "Adicionar Membro"; a `TeamView` lê o `teamNotice` do histórico."
- **UI-03**, se necessário (§5) — "> **Revisão (data) — Team 05:** itens intermediários do breadcrumb sem `name` usam o `path` resolvido do registro."

---

## 13. Critérios de aceite

- [x] "Adicionar Membro" leva a `/configuracoes/equipe/novo`, com o breadcrumb "Início › Configurações › Equipe › Novo Membro".
- [x] Um e-mail novo mostra o ícone verde e o aviso "Novo usuário elegível" depois de uma pausa na digitação, com **uma** requisição.
- [x] E-mail da própria equipe ou de outro restaurante mostra o erro no campo e bloqueia o envio.
- [x] Sem conexão no `check-email`, o envio continua possível e o backend decide.
- [x] Sem escolher o cargo, o envio mostra "Escolha o cargo do colaborador."
- [x] Cadastro bem-sucedido abre o diálogo com a senha, que só fecha por "Concluir e Fechar".
- [x] "Copiar Senha" copia e mostra "Copiado!"; com a Clipboard API bloqueada, a senha continua visível e selecionável.
- [x] "Concluir e Fechar" volta à lista, com o novo membro como "Aguardando primeiro acesso" e o aviso de sucesso.
- [x] A senha não aparece no cache do vue-query, na store, no armazenamento do navegador, na URL nem no histórico (conferido nos testes).
- [x] Com o diálogo aberto, o "Voltar" do navegador não sai da página.
- [x] "Gerar nova senha provisória" pede confirmação, mostra a nova senha e não aparece na própria linha.
- [x] O funcionário cadastrado entra com a senha provisória, cai em "Crie sua senha" (Auth 15) e depois no Painel.
- [x] Axe sem violações na página e no diálogo (stories `Team/AddMemberView` e `Team/TemporaryPasswordDialog`).

## 14. Casos de teste

Com `vitest` e `@vue/test-utils`, `teamService` substituído por mock, router de teste com `createMemoryHistory` e `vi.useFakeTimers()` no `check-email`.

### Schemas

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `addMemberFormSchema` completo, sem telefone | Aceito |
| 02 | `role: null` | "Escolha o cargo do colaborador." |
| 03 | E-mail com acento (`joão@exemplo.com`) | Aceito |
| 04 | `issuedPasswordSchema` com o exemplo da Team 02 §4.2 | Aceito |
| 05 | `issuedPasswordSchema` sem `temporary_password` | Recusado; os `issues` não contêm o valor de nenhum campo |
| 06 | `emailCheckSchema` com `status: 'unknown'` | Recusado |

### `useEmailCheck`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 07 | Digitar "fe" | Nenhuma requisição |
| 08 | Digitar um e-mail válido e esperar 399 ms | Nenhuma requisição |
| 09 | Esperar 400 ms | Uma requisição, com o e-mail em minúsculas e sem espaços no corpo |
| 10 | Trocar o e-mail com a primeira requisição em andamento | Primeira cancelada (`signal.aborted`); estado reflete só a segunda |
| 11 | Resposta `available` | Estado `available`; aviso verde visível |
| 12 | Resposta `already_member` | Erro do campo; envio bloqueado |
| 13 | Resposta `email_in_use` | Erro do campo; envio bloqueado |
| 14 | Erro de rede | Estado `unknown`; dica visível; envio permitido |

### `useAddMember`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 15 | `201` | `issued` preenchido; `invalidateQueries(['team'])`; `mutation.reset()` chamado |
| 16 | Envio com telefone vazio | `phone: null` no corpo |
| 17 | `409 MEMBER_ALREADY_EXISTS` | Erro no e-mail com o complemento sobre gerar nova senha; foco no e-mail |
| 18 | `409 EMAIL_ALREADY_REGISTERED` | Erro no e-mail |
| 19 | `422` com `role` | Erro abaixo dos cartões de cargo |
| 20 | Erro de rede | Alerta geral; campos mantidos |
| 21 | `finish()` | `issued = null`; navega para `equipe` com `state.teamNotice` sem a senha |
| 22 | Cache do vue-query depois do `201` | Nenhuma entrada com a senha (`queryClient.getMutationCache()` vazio) |

### `TemporaryPasswordDialog`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 23 | Aberto | Título, nome, e-mail, senha visível, foco em "Copiar Senha" |
| 24 | `Esc` e clique fora | Continua aberto |
| 25 | Sem botão X | Nenhum botão "Fechar" no diálogo |
| 26 | "Copiar Senha" | `navigator.clipboard.writeText` com a senha; "Copiado!" |
| 27 | Clipboard falha | "Não foi possível copiar"; senha continua visível |
| 28 | `variant="reset"` | Texto "Nova credencial emitida… A senha anterior deixou de funcionar." |
| 29 | Leitor de tela | Texto oculto com os caracteres separados; texto visual com `aria-hidden` |
| 30 | "Concluir e Fechar" | Emite `finish`; painel desmontado |

### Navegação e lista

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 31 | `/configuracoes/equipe/novo` como `stockist` | `forbidden` |
| 32 | Breadcrumb em `/configuracoes/equipe/novo` | "Início › Configurações › Equipe › Novo Membro", "Equipe" com link para a lista |
| 33 | `router.back()` com o diálogo aberto | Navegação cancelada |
| 34 | Sessão cai com o diálogo aberto | Vai para o login; senha descartada |
| 35 | `TeamView` com `teamNotice` no histórico | Aviso de sucesso; `teamNotice` removido de `history.state` |
| 36 | "Gerar nova senha provisória" na própria linha | Não aparece |
| 37 | Gerar nova senha para um ativo → confirmar | `resetPassword(id)`; confirmação fecha; diálogo abre com `variant="reset"` |
| 38 | Confirmação para um inativo | Texto com "O acesso continua desativado até você reativá-lo." |
| 39 | Gerar nova senha → `404` | Diálogo de confirmação fecha; aviso de lista atualizada |
| 40 | "Concluir e Fechar" depois da nova senha | Senha descartada; aviso "Nova senha provisória de {nome} emitida." |
