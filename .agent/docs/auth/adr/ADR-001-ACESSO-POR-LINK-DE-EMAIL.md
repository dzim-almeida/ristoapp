# ADR-001 (auth) — Acesso por link de e-mail

| Campo | Valor |
|-------|-------|
| Status | Proposta (2027-01-02), adotada na branch `feat/auth-email-senha-link` com as decisões assumidas da §5; falta a aprovação do dono do produto |
| Módulos | `auth`, `team`, `core` |
| Substitui | A senha provisória da [ADR-001 do team](../../team/adr/ADR-001-FUNCIONARIO-EMPRESA-UNICA.md) (§2, §4.1, §4.2) e, para este fluxo, as decisões 1.2 e 3.1 do [acordo do auth](../ACORDO.md) |
| Specs | CORE-06, Auth 31 a 36, Team 08 e 09 ([roteiro](../../../specs/auth/ROTEIRO-ACESSO-POR-LINK.md)) |

## 1. Contexto

- O cadastro de empresa abre sessão sem provar que o e-mail é de quem cadastrou. Quem erra o e-mail perde a conta, e dá para ocupar o e-mail de outra pessoa.
- O funcionário recebe uma senha provisória que o admin vê e repassa por fora do sistema (WhatsApp, papel). O admin conhece a credencial por até 7 dias.
- Render e Resend estão em produção, então o sistema já consegue entregar e-mail.

## 2. Decisão

1. **`users.email_verified_at`** diz se o e-mail foi confirmado (nulo = não). Sem confirmação não há sessão.
2. **Ninguém recebe senha pronta.** O sistema envia um link de uso único, e a pessoa cria a própria senha em `/definir-senha`. Usar o link confirma o e-mail.
3. **Uma tabela, `password_setup_tokens`**, para os três casos: cadastro de empresa (`signup`), convite (`invite`) e nova senha pedida pelo admin (`reset`). Guarda só o SHA-256 de 32 bytes aleatórios.
4. **O token vai no fragmento da URL** (`/definir-senha#token=...`). O navegador não envia o fragmento ao servidor nem no `Referer`. A tela o apaga da barra e o manda no corpo de um `POST`. É a única exceção ao `api-contract.md` §1.5.
5. **Abrir o link não o consome:** antivírus e pré-visualizações de e-mail abrem links sozinhos. Só o `confirm` consome, com a linha travada.
6. **Validade:** 72 h no convite; 24 h no cadastro, no link de nova senha e no reenvio pedido pela pessoa. Link novo revoga os anteriores. Até 3 por conta por hora, com 60 s entre eles.
7. **O cadastro público não revela e-mails:** responde `202` igual para e-mail novo ou existente, e o dono de uma conta existente é avisado por e-mail. O CNPJ repetido continua `409`, porque é dado público e o dono precisa saber.
8. **Cadastro de empresa nunca confirmado e vencido pode ser apagado** (usuário, vínculo e empresa) por um novo cadastro com o mesmo e-mail ou CNPJ. É exceção à SPEC-08 §5.1: nunca houve sessão, logo não há histórico.
9. **O código de 6 dígitos da recuperação do admin não muda** (Auth 19). Funcionário continua pedindo o link ao admin.

## 3. Consequências

- O acesso depende da entrega do e-mail. As telas oferecem sempre "Pedir novo link", e o admin vê se o envio foi aceito (`email_sent`).
- Funcionário precisa de e-mail próprio e real.
- Backend e frontend vão juntos para produção: o contrato do cadastro e o do `team` mudam.
- Três migrações: **M1** expandir (todos os usuários atuais ficam confirmados), **M2** ativar (sem o default, usuário novo nasce não confirmado) e **M3** limpar, pelo menos 7 dias depois.
- Quem tem senha provisória pendente na virada termina pelo fluxo antigo, mantido até a M3.
- `APP_BASE_URL` é obrigatória em produção.

### Riscos aceitos

- **Inferência pelo CNPJ:** dois cadastros seguidos com o mesmo CNPJ livre revelam, pelo `409` do segundo, se o e-mail do primeiro era novo. Reduzido pelo limite por IP.
- **CNPJ preso por até 24 h** quando a pessoa erra o e-mail. A tela explica o prazo.
- **Rastreamento de cliques do Resend:** é configuração do domínio. Ligado, o link passaria pelo Resend. Precisa ficar desligado (conferência manual; o código não altera o domínio).
- **O fragmento fica no histórico do navegador** até a tela o substituir, e no e-mail da pessoa até vencer. Uso único e validade curta limitam o dano.

## 4. Alternativas descartadas

| Alternativa | Por quê não |
|-------------|-------------|
| Token na query string | Vai para logs de acesso, histórico e `Referer` |
| Código de 6 dígitos também no convite | Exige digitar e-mail e código, e vale minutos; o convite precisa durar dias |
| JWT no link | Não dá para revogar nem garantir uso único sem tabela |
| Confirmar o e-mail e manter a senha no cadastro | Quem cadastrasse o e-mail de outra pessoa deixaria uma senha conhecida esperando a confirmação dela |
| `password_hash` nulo | Todo caminho que confere senha teria de tratar o nulo; um hash aleatório inutilizável não muda nada neles |

## 5. Decisões assumidas (aguardam o dono do produto)

E-mail real obrigatório para funcionário; cadastro sem senha; resposta igual para e-mail existente; validades e limites do item 6; funcionário não recupera a senha sozinho; convite também substitui cadastro público vencido com o mesmo e-mail.

## 6. Como reverter

Até a M3, voltar o código anterior funciona com o banco já migrado, desde que o default de `email_verified_at` seja recolocado. Depois da M3, o fluxo de senha provisória precisa de migração nova.
