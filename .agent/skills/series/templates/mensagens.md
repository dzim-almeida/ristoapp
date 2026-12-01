# Modelo — mensagens entre as sessões

Use `send_message`. Mensagens são curtas, e a que sai da coordenadora começa com "Mensagem do orquestrador (sessão que criou você), autorizada pelo usuário.". Use prioridade `next` para não interromper o turno em andamento.

## 1. Coordenadora → Backend: avisar o frontend

```text
Há agora uma sessão de FRONTEND paralela, na branch `<branch-front>` (saída da `<branch-série>`). O id dela: `<id-do-frontend>`. Ela espera o seu backend para destravar os passos dela. Pedido novo, sem mudar nada do que você já faz:

1. Ao concluir (spec em `completed/`, commit feito e PUSH em `origin/<branch-série>`) cada uma destas specs, envie UMA mensagem curta com `send_message` à sessão de frontend: <lista>. Formato: "<Spec NN> concluída; commit <hash> em origin/<branch-série>". Se alguma já estiver concluída e enviada, avise agora com o hash.
2. Só envie depois do push, nunca antes (o frontend faz `git merge origin/<branch-série>` ao receber).
3. Continue exclusivamente na `<branch-série>`; NÃO mexa na `<branch-front>`. Ao final, o frontend é mesclado de volta; não crie PR.
4. Nos arquivos de docs compartilhados, acrescente linhas no fim da seção em vez de reordenar.
Todo o resto das suas instruções continua valendo.
```

## 2. Coordenadora → Frontend: reforço de fidelidade ao Figma

```text
Reforço do orquestrador, a pedido do usuário:
1. O Figma é o PROTÓTIPO; os padrões do sistema prevalecem. Ordem: spec ativa > UI-01 (tokens, escala tipográfica, `Base*`, divergências do §9) > padrões do código existente > frame. Use `Base*` e tokens mesmo quando o desenho usar hex solto ou espaçamento diferente. Quando divergir, siga o padrão, registre como divergência intencional e cite no relatório. Pare e pergunte só se a diferença mudar comportamento, texto da spec, ou parecer erro do Figma (skill `design` §4).
2. Verificação visual de CADA tela (skill `design` §3) ao concluir cada spec de tela, com o relatório "Fidelidade — <Tela>". Larguras: a do frame (conferida no `get_metadata`) mais 768 e 390.
3. CONFIRA JÁ no início se você tem o Figma MCP (`get_metadata`, `get_design_context`, `get_screenshot`). Se não tiver, não improvise: implemente pela spec, marque a verificação visual como "não verificada: sem acesso ao Figma" e avise a coordenadora.
4. A verificação ponta a ponta só roda depois do merge final; por spec valem testes, `vue-tsc`, lint, `axe` nas stories e a verificação visual.
```

## 3. Coordenadora → ambas: retomada depois do limite de uso

```text
Retomada. A sessão parou pelo limite de uso, não por erro. Estado no `origin` quando retomei: <o que está concluído e o último commit de cada branch>. O sistema marcou `unpushed_work`: confira o `git status`, dê push do que estiver commitado e termine o que estava em andamento. <Backend:> Avise o frontend das specs já concluídas, se ainda não avisou, e siga com <próxima spec>. <Frontend:> Rode o gate e siga com <próximo passo>. As regras de antes continuam valendo.
```

## 4. Coordenadora → Frontend: correção de rumo

Quando a coordenadora percebe que errou (ex.: disse que uma spec do backend destrava um passo que, no roteiro, depende de outra): corrija na mesma mensagem, em uma linha, e remeta ao roteiro.

```text
Correção minha: a spec <X> do frontend não depende só da <A>, ela depende também da <B> (roteiro, passo <N>). Vale o roteiro e o seu gate.
```
