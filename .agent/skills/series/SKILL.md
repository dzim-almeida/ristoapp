---
name: series
description: Conduz uma série nova do RistoApp do acordo à implementação em várias sessões. Fecha o acordo em lotes (dependências e conflitos do sistema, cada um com 3 sugestões e 1 recomendação, só os relevantes), abre o design numa sessão separada, e coordena duas sessões de implementação (backend e frontend) por mensagens e gate de dependência. Use ao planejar um módulo ou série que cruza camadas, ao abrir uma sessão de design e ao coordenar sessões em paralelo.
---

# Skill `series` — do acordo à implementação em várias sessões

> Caminhos com `@/` são relativos a `.agent/`. Esta skill é o **fio condutor**: o detalhe de cada fase está num arquivo desta pasta, que você abre só quando a fase começa. Escrever specs continua sendo da skill [`spec`](../spec/SKILL.md).

## 0. Princípios

- **O agente propõe, o usuário decide.** Toda escolha relevante chega com 3 sugestões e 1 recomendação.
- **Só o relevante vai ao usuário.** O que não muda arquitetura, dados, segurança, contrato da API, outro módulo ou escopo vira decisão leve, aceita pela recomendação e listada no fim.
- **Uma sessão por trabalho, com contexto renovado.** Design e cada camada de implementação rodam em sessões filhas próprias. A sessão que fechou o acordo **coordena**, não implementa.
- **O roteiro e o `origin` são a fonte da verdade**, não a memória da coordenadora nem o resumo de uma mensagem.
- **Nada em laço de espera.** Sessão sem o que fazer termina o turno; a mensagem ou o usuário a acordam (`AGENT.md` §7).
- **Commit, push e PR só com autorização** (`AGENT.md` §6.2). Autorização antecipada vale só para a branch e a sessão citadas, e **nunca** cobre PR.

## 1. Quando usar

| Situação | Use |
|----------|-----|
| Módulo ou série que cruza backend e frontend, com tela nova | Esta skill, da fase 1 à 6 |
| Série só de backend, ou só de frontend | Esta skill nas fases 1, 2 e 4 (acordo, specs, roteiro); implementação em uma sessão |
| Uma spec avulsa, sem decisão em aberto | A skill `spec`, sem esta |
| Acompanhar um PR depois de aberto | A skill `pr-loop` |

## 2. As fases

| # | Fase | Quem | Entrega | Detalhe |
|---|------|------|---------|---------|
| 1 | **Acordo** | Coordenadora com o usuário | `@/docs/{module}/ACORDO.md` fechado, decisões numeradas | [`acordo.md`](./acordo.md) |
| 2 | **Specs de backend** | Coordenadora | Specs de backend aprovadas, num lote; roteiro **em espera** | Skill `spec` §2.4 e §2.5 |
| 3 | **Design** | Sessão de design (filha) | Frames aprovados em rodadas, `figma/LINKS.md` | [`sessao-design.md`](./sessao-design.md) |
| 4 | **Volta do design** | Coordenadora | Revisões nas specs de backend, specs de frontend, índice e `ROTEIRO-IMPLEMENTACAO.md` | [`sessao-design.md`](./sessao-design.md) §6 e skill `spec` §2.6 e §2.7 |
| 5 | **Implementação** | Sessões de backend e de frontend (filhas), em paralelo | Specs concluídas, um commit por spec | [`sessoes-paralelas.md`](./sessoes-paralelas.md) |
| 6 | **Fechamento** | Coordenadora, com o usuário | Branches integradas, verificação ponta a ponta, docs, PR único | [`sessoes-paralelas.md`](./sessoes-paralelas.md) §9 |

Ordem importante: o design vem **depois** das specs de backend e **antes** das de frontend. O desenho muda detalhes das specs de backend (campos, estados) e a spec de frontend nasce já com o Inventário do Figma.

Os modelos de prompt e de mensagem estão em [`templates/`](./templates/): `prompt-design.md`, `prompt-implementacao.md` e `mensagens.md`.

## 3. Papéis

| Papel | Faz | Não faz |
|-------|-----|---------|
| **Coordenadora** (a sessão que fechou o acordo) | Conduz o acordo, escreve specs e roteiro, cria as sessões filhas, passa as regras, confere o `origin`, relata ao usuário, retoma sessões paradas | Não implementa código de produção. Não commita código das filhas |
| **Sessão de design** | Monta as telas no Figma a partir do acordo, em rodadas | Não edita spec nem código |
| **Sessão de backend** | Implementa as specs de backend na branch da série; avisa o frontend a cada spec que o destrava | Não toca em `frontend/` nem na branch do frontend |
| **Sessão de frontend** | Implementa as specs de frontend na branch própria; espera o backend pelo gate | Não dá push na branch do backend; não abre PR |

## 4. Regras que valem em todas as fases

1. **Divergência encontrada → registrar e perguntar**, nunca corrigir a spec em silêncio. Spec aprovada só muda por nota "Revisão N" (skill `spec` §3).
2. **Critérios de parada das filhas** (vão em todo prompt): decisão que a spec não prescreve; impacto significativo no sistema; código de produção fora de "Arquivos afetados" da spec.
3. **Figma é protótipo.** Ordem de autoridade: spec ativa > UI-01 (tokens, `Base*`, divergências do §9) > padrões do código existente > frame.
4. **Relato ao usuário em formato fixo:** concluído e enviado (spec, commit) · em andamento · próximo passo · decisão pendente (ou "nada para decidir").
5. **Erro da coordenadora é corrigido em voz alta**, na mesma mensagem em que ela percebe.
6. **Falha de ambiente** vira "não verificado, com o motivo" e segue o `AGENT.md` §7 ("Limite de tentativas").

## 5. Checklist de saída

- [ ] Acordo com status "fechado", decisões numeradas, decisões leves confirmadas pelo usuário (`acordo.md` §7).
- [ ] Specs de backend aprovadas; roteiro **não** escrito antes do design (ou marcado "em espera").
- [ ] Sessão de design aberta com o prompt do modelo; frames aprovados; `LINKS.md` e registro das revisões das specs.
- [ ] Specs de frontend escritas com Inventário do Figma; roteiro com dependências e verificação final.
- [ ] Sessões de implementação criadas com o prompt do modelo, cada uma na sua branch, com o gate e o protocolo de mensagens.
- [ ] Fechamento conforme `sessoes-paralelas.md` §9.
- [ ] Linha do módulo no `AGENT.md` §1 e no `CODEMAP.md` atualizadas quando o módulo mudar de situação.
