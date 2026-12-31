# Índice — aprendizados do módulo `components`

Leia este índice nas tarefas do módulo `components` (skill `doc` §2) e abra só os aprendizados que a tarefa toca. Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Reka UI: o foco volta num `setTimeout` e o conteúdo só sai no `animationend`](./2026-09-29-reka-async-close-in-tests-and-browser.md) | testes · navegador | Testes ou verificação de menus, diálogos e selects que abrem e fecham |
| [Reka UI: item desabilitado e focável exige `as-child`, sem `data-disabled`](./2026-09-29-reka-disabled-focusable-item.md) | componente | Item ou opção desabilitada que precisa continuar alcançável pelas setas |
| [Itens da Reka: não estilizar `:focus-visible` à parte do destaque](./2026-09-29-reka-roving-focus-no-focus-visible-style.md) | estilo | Estado de foco ou destaque de itens com foco móvel (menu, select, grupo de opções) |
| [Axe em lote nas stories: `axe-core` servido pelo Storybook](./2026-10-01-axe-in-storybook-iframes.md) | acessibilidade | Critério de "axe sem violações" das specs de UI |
| [`BaseDecimalInput` abria vazio quando o formulário se preenchia durante a montagem](./2026-10-08-decimal-input-empty-after-form-reset.md) | componente · formulário | Campo decimal que aparece vazio com o valor certo no formulário, ou ao mexer no `BaseDecimalInput` |
| [Reka RadioGroup: setas não andam no jsdom e o keyup sintético cancela a seleção](./2026-10-01-reka-radio-arrows-jsdom-and-automation.md) | testes · navegador | Testes ou verificação de navegação por setas em grupos de opção |
| [Reka UI no jsdom: o período só fecha com um dia em destaque, e o combobox precisa de `scrollIntoView`](./2026-10-13-reka-range-calendar-combobox-jsdom.md) | testes · componente | Testes de calendário de período ou de combobox da Reka, ou ao controlar o texto de um `ComboboxInput` |
| [O padrão de um `defineModel` fica só no filho: o pai lê `undefined` até a primeira edição](./2026-11-10-defineModel-default-stays-in-the-child.md) | componente · formulário | Ao ligar `v-model` num componente cujo `defineModel` tem `default`, ou com uma ação que só funciona depois de editar um campo |
| [Combobox da Reka sem seleção persistente: o campo guarda o texto depois de escolher](./2026-11-20-reka-combobox-input-keeps-text-without-selection.md) | componente | Busca que age ao escolher (`searchOnly`) ou ao controlar o texto de um `ComboboxInput` |
| [Combobox da Reka: o Enter não faz nada quando o termo troca as opções](./2026-11-20-reka-combobox-highlight-lost-on-new-options.md) | componente · testes | Busca que troca as opções a cada termo, ou teste de Enter num combobox |
| [Layout medido: `clientWidth` inclui o padding, e parte que aparece depois não é observada](./2026-11-20-measured-layout-padding-and-late-parts.md) | componente · layout | Componente que escolhe o layout medindo larguras (`ResizeObserver`), ou parte com `v-if` que entra na conta |
| [Comentário antes do elemento raiz faz o template virar fragmento e os atributos não caem na raiz](./2026-12-19-comment-before-root-breaks-attrs.md) | componente | Ao criar um componente `Base*` com raiz única, ou quando `class` e `data-part` passados de fora não chegam à raiz |
| [Select da Reka: o rótulo da opção escolhida não muda quando as opções mudam](./2026-12-31-reka-select-keeps-old-label.md) | componente · testes | Select com contagem ou texto que muda no rótulo, ou componente novo sobre o `SelectRoot` |
| [O botão que some leva o foco, e o teste do foco pode passar à toa](./2026-12-30-focus-lost-when-the-used-button-leaves.md) | acessibilidade · testes | Botão que some ao ser usado ("Ver todos", avisos com ação), diálogo aberto a partir do menu do celular, ou teste que confere o foco |
