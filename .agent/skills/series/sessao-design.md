# Fases 3 e 4 — Design em sessão separada e volta para as specs

> Parte da skill [`series`](./SKILL.md). Como **implementar** uma tela a partir do Figma é da skill [`design`](../design/SKILL.md). Aqui está como **desenhar** as telas numa sessão própria e o que acontece depois.

## 1. Por que uma sessão separada

- O desenho consome muito contexto (leitura e escrita de frames) e **não deve poluir** a sessão que coordena.
- Uma sessão nova, com contexto renovado, parte do acordo fechado, sem as hipóteses descartadas da conversa.
- O resultado é um conjunto de frames **aprovados em rodadas**, e não um rascunho misturado com a implementação.

## 2. Quando abrir

Quando as duas condições valem:

1. `ACORDO.md` com status "fechado" e a lista de **telas e estados** (acordo, seção de consequências).
2. Specs de backend aprovadas, para o desenho saber os campos e os erros reais.

Antes de abrir, **pergunte ao usuário** o modelo e o esforço da sessão. Se o Figma MCP não estiver disponível para a coordenadora, avise: a sessão de design precisa dele.

## 3. Quem abre

A **coordenadora** cria a sessão (`create_session`) com o prompt do modelo [`templates/prompt-design.md`](./templates/prompt-design.md), preenchido. O usuário não precisa escrever o prompt: ele só aprova. Registre o id da sessão de design para conferir o andamento.

## 4. O que o prompt precisa dizer

- **O que o Figma existente é.** Se já houver telas no arquivo, elas são **inspiração**: a sessão molda e corrige para as telas do módulo; as telas finais saem do **acordo**, não do rascunho.
- **Quais telas e estados** desenhar (lista do acordo), incluindo vazio, erro, carregando e permissão negada.
- **Padrões do sistema valem sobre o desenho:** tokens, `Base*`, UI-01 §9. Sem dark mode e sem variação que o acordo não pediu.
- **Textos exatos**, aprovados no acordo ou na spec.
- **Onde entregar:** nome dos frames, `figma/LINKS.md` com cada `node-id`, e o que ficou **sem frame** (descrito apenas).
- **Limites:** não edita spec, não escreve código, **não apaga frame sem pedido do usuário**.
- **Rodadas:** ao fim de cada rodada, a sessão lista os frames e as perguntas e **espera o usuário**.

## 5. Rodadas de aprovação

1. A sessão entrega uma rodada (telas principais primeiro, estados depois).
2. O usuário aprova ou pede ajuste; a sessão ajusta **só** o pedido.
3. Repita até aprovar. O design só está pronto com a aprovação **explícita** do usuário.
4. A sessão commita só o `LINKS.md` (e arquivos de docs do design) na branch da série, **se o usuário autorizar** o commit.

## 6. Volta do design (fase 4)

Feita pela coordenadora, **uma coisa por vez**, com aprovação entre elas:

1. **Registre o que o desenho mudou** em `@/docs/{module}/figma/REVISOES-DAS-SPECS.md`: por spec de backend, o que muda (campo, estado, erro) e o que **ainda não tem frame**.
2. **Aplique as revisões** nas specs de backend como "Revisão N" (skill `spec` §3). Não edite em silêncio.
3. **Escreva as specs de frontend** com o modelo da skill `spec` §3, incluindo o **Inventário do Figma** (o que o frame mostra e o que é sobra de design).
4. Para tela **sem frame**, proponha o **desenho mínimo** ao usuário, que aprova antes de entrar na spec. Ajustes finos saem da verificação visual da implementação.
5. **Divergência do Figma com o sistema** (ex.: chip cheio no desenho, pílula clara na spec): a spec vence; registre como divergência intencional.
6. Só então escreva o **índice** e o **roteiro** (skill `spec` §2.6 e §2.7).

## 7. Checklist

- [ ] Acordo fechado e specs de backend aprovadas antes de abrir.
- [ ] Prompt do modelo preenchido; modelo e esforço confirmados com o usuário.
- [ ] Telas e estados do acordo desenhados, aprovados em rodadas.
- [ ] `LINKS.md` com todos os `node-id`; lista do que ficou sem frame.
- [ ] `REVISOES-DAS-SPECS.md` escrito; revisões aplicadas nas specs de backend.
- [ ] Specs de frontend com Inventário do Figma; telas sem frame com desenho mínimo aprovado.
- [ ] Roteiro escrito só depois de tudo acima.
