# 📐 Especificação de Negócio · <Módulo>

> 📐 Você está na **Especificação de Negócio** do módulo de <Módulo>: as regras que o sistema **precisa** cumprir, escritas para produto, QA e engenharia. Quer a versão leve? Veja a [Visão Geral]({{link:visao-geral}}). Quer saber como foi construído? Veja a [Documentação Técnica]({{link:tecnico}}).

| | |
|---|---|
| **Módulo** | <Módulo> (`<module>`) |
| **Situação** | <Implementado> (<Specs NN a NN>) |
| **Público** | Produto, QA, engenharia e implantação |
| **Atualizado em** | <DD/MM/AAAA> |

---

## 1. Objetivo

<Uma ou duas frases: o resultado que o módulo garante para o restaurante, em negrito nos pontos-chave.>

---

## 2. Responsabilidades

Cada regra tem **um dono só**. Quando outro módulo precisa dela, ele aponta para cá em vez de repetir.

| ✅ <Módulo> é dono de | 🚫 Não é dono de (fica com [<Outro módulo>]({{link:<outro-módulo>:negocio}})) |
|---|---|
| <Responsabilidade> | <Responsabilidade do outro módulo> |

---

## 3. Atores

| Ator | Quem é | O que faz neste módulo |
|------|--------|------------------------|
| **<Ator>** | <Quem é no restaurante> | <Ações neste módulo> |

---

## 4. Entidades de negócio

| Entidade | Definição |
|----------|-----------|
| **<Entidade>** | <Definição sem termos técnicos> |

---

## 5. Regras de negócio

### 5.1. <Grupo de regras>

| ID | Regra |
|----|-------|
| **RN-<PREFIXO>-01** | <Regra atômica e verificável, com os pontos-chave em negrito> |

<!-- Repita um subtítulo por grupo (ex.: identidade, acesso, sessão, permissão). Os IDs seguem numerados entre os grupos. -->

---

## 6. Casos de uso

**UC-<PREFIXO>-01 · <Nome do caso de uso>**

- **Ator:** <Ator>

**Pré-condição:** <estado necessário>

**Fluxo principal:**
- <Passo, citando a regra (RN-<PREFIXO>-NN) quando houver>

**Fluxos alternativos:**
- <Situação>: <o que o sistema faz>

**Pós-condição:** <estado final>

---

## 7. Ciclo de vida

<!-- Opcional: só se o módulo tiver estados (acesso, ordem, documento). Diagrama ASCII em bloco de código. -->

```
[Estado A] ──ação──► [Estado B] ──ação──► [Estado C]
```

---

## 8. Mensagens ao usuário

| Situação | Mensagem |
|----------|----------|
| <Situação> | "<Texto exato da interface ou da API>" |

---

## 9. Campos de <formulário>

<!-- Uma tabela por formulário relevante. -->

| Campo | Obrigatório | Regra |
|-------|-------------|-------|
| <Campo como aparece na tela> | <Sim/Não> | <Regra ou RN-<PREFIXO>-NN> |

---

## 10. Prazos e limites

| Item | Valor |
|------|-------|
| <Item> | <Valor com unidade> |

---

## 11. Decisões de negócio

### ADR-<NNN> · <Título>
`Aceita em DD/MM/AAAA`

**Contexto:** <por que a decisão foi necessária>

**Decisão:**
1. <Ponto da decisão>

**Consequências aceitas:**
- <Consequência>

**Como reverter:** <caminho>, com detalhes na [Documentação Técnica]({{link:tecnico}}).

---

## 12. Fora do escopo atual

- <Item adiado> (<planejado, se houver plano>)

> ⚠️ **Antes de abrir para clientes:** <pendência de lançamento, se houver>.
