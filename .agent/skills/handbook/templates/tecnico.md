# ⚙️ Documentação Técnica · <Módulo>

> ⚙️ Você está na **Documentação Técnica** de <Módulo>: como o módulo foi construído. O "o quê" está na [Visão Geral]({{link:visao-geral}}) e as regras de negócio (RN-<PREFIXO>-xx e ADRs) na [Especificação de Negócio]({{link:negocio}}).

**Módulo:** `<module>` (código em `<backend/src/modules/...>` e `<frontend/src/features/...>`)
**Público:** equipe de engenharia, revisores técnicos e auditoria
**Situação:** <implementado> (<Specs NN a NN>)
**Atualizado em:** <DD/MM/AAAA>

<Parágrafo que lista o que o documento cobre e aponta para a Técnica do módulo vizinho, quando houver: [<Outro módulo>]({{link:<outro-módulo>:tecnico}}).>

---

## 1. Escopo e responsabilidades

O módulo `<module>` é dono de:

- **<Área>:** <o que inclui>.

Fora do escopo atual: <itens, iguais aos da Especificação de Negócio §12>.

---

## 2. Stack

| Camada | Tecnologia | Uso no módulo |
|--------|------------|---------------|
| <Camada> | <Tecnologia> | <Uso específico> |

---

## 3. Arquitetura

### 3.1. Backend

```
backend/src/modules/<code>/
  <arquivo>.py              <responsabilidade>
```

**Direção das dependências:** <direção e exceções do módulo>.

### 3.2. Frontend

```
frontend/src/features/<code>/
  <pasta ou arquivo>        <responsabilidade>
```

---

## 4. Modelo de dados

### 4.1. Diagrama

```
<tabela_a> 1 ──── N <tabela_b>
```

### 4.2. `<tabela>`: <papel>

| Coluna | Tipo | Regras |
|--------|------|--------|
| `<coluna>` | <TIPO> | <constraint, nome da constraint, RN relacionada> |

### 4.N. Migrações

| Revisão | Descrição |
|---------|-----------|
| `<hash>` | `<mensagem>`: <o que muda> |

---

## 5. <Mecanismos do domínio>

<!-- O núcleo técnico próprio do módulo. Ex.: auth → credenciais e tokens; inventory → custo médio e conversão de unidades; production → reservas e ledger. Prazos com a origem (constante ou variável de ambiente). -->

| Item | Valor | Origem |
|------|-------|--------|
| <Item> | <Valor> | `<CONSTANTE_OU_VARIAVEL>` |

---

## 6. API

### 6.1. Endpoints

| Método e rota | Autenticação / cargo | Resposta de sucesso |
|---------------|----------------------|---------------------|
| `<MÉTODO> /api/v1/<rota>` | <dependência ou cargos> | `<status>` + `<Schema>` |

### 6.N. `<MÉTODO> /<rota>`

<Corpo de exemplo (fictício), normalizações, validações e resposta.>

### 6.M. Códigos de erro

| Código | HTTP | Quando | Mensagem ao usuário |
|--------|------|--------|---------------------|
| `<CODE>` | <status> | <condição> | "<texto exato>" |

---

## 7. Fluxos

### 7.1. <Fluxo>

```
1. <Passo>
   └─ <desvio> → <status> <CODE>
```

---

## 8. Autorização e isolamento entre restaurantes

<Cargos exigidos por rota, uso do `SecurityContext`, filtro por `company_id`, `404` para registro de outra empresa.>

---

## 9. Contrato público (`public.py`)

<Funções e tipos expostos a outros módulos, quem os consome e regras (sem models do ORM, sem `commit`).>

---

## 10. Frontend

### 10.1. Rotas

| Rota | Nome | Meta |
|------|------|------|
| `/<rota>` | `<name>` | <roles, guestOnly...> |

### 10.2. Telas

| Tela | Componentes | Detalhes |
|------|-------------|----------|
| <Tela> | `<View>`, `<Component>` | <comportamentos relevantes> |

---

## 11. Segurança: ameaças e mitigações

| Ameaça | Mitigação |
|--------|-----------|
| <Ameaça> | <Mitigação no módulo> |

---

## 12. Configuração

| Variável | Padrão | Regras |
|----------|--------|--------|
| `<VARIAVEL>` | <padrão do Settings> | <validação> |

---

## 13. Observabilidade

- Logger `<src.modules.code>` → <destino>.
- Eventos relevantes: `<evento>` (<NÍVEL>): <campos>.
- **Nunca** são registrados: <dados sensíveis>.

---

## 14. Testes

### 14.1. Backend

| Arquivo | Cobertura |
|---------|-----------|
| `<test_x.py>` | <o que cobre> |

<Contagem medida no §3.2 da skill.>

```bash
cd backend && uv run pytest tests/modules/<code>
```

### 14.2. Frontend

<N> testes em <M> arquivos cobrem <áreas>.

```bash
cd frontend && npx vitest run src/features/<code>
```

---

## 15. Operação

<Seeds, comandos de migração, rotinas de suporte. Exemplos com dados fictícios.>

---

## 16. Limitações conhecidas e evolução

| Item | Situação |
|------|----------|
| <Item> | <Situação e caminho de evolução> |

---

## 17. Histórico de construção

| Spec | Entrega |
|------|---------|
| <NN> | <Entrega> |

**Decisões de arquitetura relacionadas:** <ADR-NNN, "<título>", aceita em DD/MM/AAAA>.
