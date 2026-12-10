# Modelo — prompt da sessão de design

Preencha os `<...>` e use como `prompt` do `create_session`. Título sugerido: `<Módulo>: design das telas no Figma`. Tags: `["<módulo>", "design"]`. Modelo e esforço: os que o usuário confirmou.

```text
Você é a sessão de DESIGN do módulo <Módulo> (`<module>`) do RistoApp. Contexto renovado: leia tudo do zero. A tarefa foi autorizada pelo usuário; você foi criada pela sessão coordenadora (`<id-da-coordenadora>`).

## 1. Leitura obrigatória
1. `CLAUDE.md` e `.agent/AGENT.md` por inteiro.
2. `.agent/docs/<module>/ACORDO.md`, em especial as decisões e a lista de telas e estados (seção de consequências).
3. As specs de backend em `.agent/specs/<module>/` (campos, estados e erros reais).
4. `.agent/specs/components/` (UI-01: tokens, `Base*`, divergências do §9) e `.agent/skills/design/SKILL.md`.
5. O arquivo do Figma: <link com fileKey>. Carregue a skill do plugin do Figma e abra a sessão de arquivo antes de qualquer escrita.

## 2. O que fazer
- <Se já houver telas no arquivo:> as telas existentes são INSPIRAÇÃO. Molde e corrija para as telas do módulo; as telas finais saem do ACORDO, não do rascunho.
- Desenhe as telas e os estados desta lista: <lista do acordo, incluindo vazio, erro, carregando e permissão negada>.
- Textos exatos: os do acordo e das specs. Dados de exemplo sempre fictícios.
- Os padrões do sistema valem sobre o desenho: tokens e componentes `Base*` da UI-01. Sem dark mode e sem variação que o acordo não pediu.

## 3. Rodadas
- Entregue por rodadas: telas principais primeiro, estados depois. Ao fim de cada rodada, liste os frames (nome e `node-id`) e as perguntas, e ESPERE o usuário.
- Ajuste só o que o usuário pediu. O design só está pronto com a aprovação explícita dele.

## 4. Entregas
- Frames nomeados conforme as telas do acordo.
- `.agent/docs/<module>/figma/LINKS.md` com cada frame e `node-id`.
- A lista do que ficou SEM frame (descrito apenas, como tablet e celular se o usuário não pediu o desenho).

## 5. Limites
- Não edite spec nem código. Não apague frame sem pedido do usuário.
- Commit e push só no arquivo `LINKS.md` e docs do design, na branch `<branch-da-série>`, e só se o usuário disser "commita e sobe". Nunca PR.
- Pare e pergunte se o desenho exigir mudar comportamento ou texto do acordo.
```
