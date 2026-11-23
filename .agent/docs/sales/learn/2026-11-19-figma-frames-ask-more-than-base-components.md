# Os frames de Vendas pedem mais do que os componentes `Base*` oferecem: confira antes de codar

- **Data:** 2026-11-19
- **Módulo:** sales
- **Spec relacionada:** Sales 10
- **Tipo:** padrão validado

## Contexto
Os frames do `sales` foram desenhados pelo agente com elementos que os `Base*` não tinham (legenda no `BaseStatCard`, selo no `BaseOptionCard`, ação à direita no `BaseAlert`), e a spec leu os cartões de orientação do rodapé como links com diálogo.

## Aprendizado
Antes de implementar uma tela, compare cada bloco do frame (`get_design_context`) com as props e os espaços do `Base*` correspondente. Faltando algo, o usuário decide (2026-11-19): acrescentar prop ou espaço opcional em `shared` (foi aprovado duas vezes) ou abrir mão do detalhe. Divergência entre o texto da spec e o frame aprovado também é pergunta: na Sales 10 valeu o frame.

## Como aplicar
Na leitura do frame, liste os elementos sem suporte nos `Base*` e pergunte tudo de uma vez, antes de codar. Diferenças de aparência que só seguem o padrão do sistema (variante de botão, tamanho do avatar, lado do rádio) vão para a nota de revisão, sem parar.
