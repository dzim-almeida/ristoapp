# RistoApp — Módulo Contagens

> **Arquivado em 2026-12-10.** Proposta de origem do módulo. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../../SUMMARY.md); decisões: [ACORDO.md](../../ACORDO.md).

**Documento de visão funcional e integração | Versão 2.0 (revisão da v0.1)**  
**Data:** 24/11/2026  
**Status:** versão final da proposta para abertura do acordo — não constitui acordo aprovado nem spec de implementação.

## Sumário

1. Visão e fundamentos
2. Integração com o RistoApp
3. Planejamento: grupos, rotinas e contagens avulsas
4. Execução, medições e progresso
5. Conferência, aprovação e conciliação
6. Regras críticas de integração
7. Entidades e relacionamentos
8. Cargos e permissões
9. Ciclo de vida e interfaces
10. Escopo por versão e requisitos originais
11. Requisitos não funcionais e critérios de aceite
12. Decisões para o acordo e organização documental
13. Referências e controle de revisão

## 1. Visão e fundamentos

Contagens será o módulo responsável por organizar, planejar, executar, conferir e conciliar o inventário físico de restaurantes. A proposta combina a organização operacional dos quatro documentos de 19/11/2026 com a infraestrutura de estoque já documentada no RistoApp.

O problema central é a diferença entre o que o sistema registra e o que existe fisicamente. Uma contagem não é, por si só, compra, consumo, descarte ou ajuste: é uma observação. Somente uma conciliação autorizada pode produzir alterações no saldo, por meio do motor existente.

### 1.1 Objetivos

- Permitir inventários periódicos e extraordinários sem planilhas paralelas.
- Facilitar a conferência de insumos em diferentes unidades, embalagens e formas de armazenamento.
- Preservar a autoria, a composição histórica, o progresso e as evidências de cada operação.
- Identificar divergências físicas e estimar seu valor sem presumir desperdício ou fraude.
- Corrigir saldos de maneira rastreável, sem romper lotes, reservas, separações ou o tratamento das vendas.
- Produzir informações úteis para compras, produção e futuros relatórios de CMV.

### 1.2 Vocabulário

| Conceito | Definição |
|---|---|
| Saldo registrado ou teórico | Saldo derivado do livro-razão do Inventory. Pode não coincidir com a existência física. |
| Estoque físico contado | Quantidade efetivamente observada, incluindo mercadoria ainda existente, mesmo se reservada, separada ou vencida. |
| Grupo | Lista operacional ordenada e reutilizável de insumos; não é categoria cadastral nem local físico. |
| Rotina | Configuração permanente de calendário, grupos e responsável padrão. |
| Execução | Ocorrência de uma rotina ou contagem avulsa, identificada individualmente. |
| Item | Resultado único de um insumo dentro de uma execução. |
| Rodada | Tentativa de conferir um item, inicial ou de recontagem. |
| Medição | Registro de quantidade, unidade, origem física e autor dentro de uma rodada. |
| Conferência | Comparação entre a medição válida e o saldo registrado na mesma referência temporal. |
| Conciliação | Aprovação administrativa e aplicação dos efeitos autorizados ao estoque e às pendências relacionadas. |
| Marco | Referência por insumo à última conciliação válida; não prova automaticamente que todas as vendas anteriores foram contempladas. |

```mermaid
flowchart LR
    A[Organizar grupos] --> B[Planejar rotina ou avulsa]
    B --> C[Executar medições]
    C --> D[Conferir divergências]
    D --> E{Resultado confiável?}
    E -->|Não| F[Recontar ou tratar pendências]
    F --> D
    E -->|Sim| G[Aprovar conciliação]
    G --> H[Histórico e ajustes rastreáveis]
```

### 1.3 Mudança de premissa dos documentos originais

Os PDFs originais encerram o fluxo com o registro histórico sem movimentar Estoque. A proposta mantém a ausência de efeitos durante o preenchimento, mas acrescenta a aprovação explícita que pode gerar ajustes. Essa mudança, assim como as demais recomendações deste documento, precisa ser formalizada no acordo.

## 2. Integração com o RistoApp

| Módulo | Responsabilidade existente documentada | Aplicação em Contagens |
|---|---|---|
| Inventory | Catálogo, categorias, SKU, embalagens, unidades, custos, saldos, lotes, porções, reservas e separações. | Reutilizar dados e regras; Inventory continua dono do saldo e das alocações. |
| Transactions | Livro-razão imutável, ajustes, custos e estornos. Motor residente no Inventory. | Gerar `stock_adjustment` com origem e referência da execução; não criar outro livro. |
| Production | OPs, reservas e consumo/produção de semi-preparados. | Conferir existência física e identificar OPs comprometidas; nunca cancelar OP automaticamente. |
| Recipes | Fichas técnicas e sub-receitas associadas a insumos semi-preparados. | Contar os insumos físicos existentes, não fichas ou ingredientes virtuais da composição. |
| Sales | Baixa por lançamento, divergências pendentes e estorno do documento. | Impedir dupla baixa e estabelecer tratamento explícito de consumos anteriores ao marco. |
| Team / Auth | Membros, papéis, sessão, autorização e isolamento por empresa. | Responsável habilitado, autor autenticado e aprovação restrita. |
| Operational | Dispositivo pareado, operador declarado e PIN. | Integração posterior; não é necessária à V1. |
| Painel / CMV | Indicadores e futuros relatórios gerenciais. | Disponibilizar resultados históricos e valores de referência; relatório completo fora da V1. |

```mermaid
flowchart TD
    C[Contagens] -->|Contrato público| I[Inventory]
    C -->|Contrato público proposto| S[Sales]
    C -->|Identidade e autorização| A[Auth / Team]
    I --> L[Livro-razão e alocações]
    P[Production] --> I
    R[Recipes] --> I
    S --> I
    C -.->|Evolução futura| O[Operational / Painel]
```

O diagrama expressa dependências propostas, não confirma contratos novos já implementados. Inventory não deve importar Contagens. A coordenação da aprovação deve acontecer em uma transação, sem commits intermediários entre módulos. O padrão documentado de monolito modular e contratos `public.py` deve prevalecer; nenhuma outra feature grava diretamente no livro-razão.

O estado mais recente documentado em Transactions confirma custo médio móvel único, superando descrições antigas de Inventory sobre valoração por última compra. A última compra é informação auxiliar, não método alternativo de valoração.

## 3. Planejamento: grupos, rotinas e contagens avulsas

### RF-01 — Visão geral

A entrada gerencial apresenta programadas hoje, em andamento, aguardando validação e concluídas no mês. Indicadores contam execuções, não rotinas; programadas hoje considera ocorrências com data prevista no dia, inclusive as já iniciadas, sem duplicação. Concluídas no mês considera conclusão efetiva e identifica estornos separadamente. Atrasadas é uma condição temporal. Datas seguem o fuso da operação.

A listagem de rotinas contém código, nome, grupos, quantidade de insumos únicos, frequência, responsável padrão, próxima programação e contexto da execução. Uma rotina ativa não implica uma execução aberta. Disponibilizar listagem ou aba de execuções que inclua avulsas, filtros combináveis por período, grupo, frequência, situação e responsável quando aplicável, busca por nome de rotina, grupo ou insumo, paginação e estados de carregamento, vazio e erro. Consultar uma tela não deve alterar saldos nem criar ocorrências implicitamente por um GET.

### RF-02 — Grupos de insumos

Admin cria, edita, ordena e inativa grupos com nome normalizado único por empresa, descrição/instruções opcionais e ao menos um insumo ativo. Seleção por nome, SKU e categoria, individual ou em lote dos resultados filtrados, sem adicionar inativos ou repetir o mesmo item dentro de um grupo. A ordem deve ser persistida, com alternativa acessível a arrastar.

Cada insumo pode integrar **zero, um ou vários grupos**. Não existe obrigação de grupo no cadastro de Estoque. Remover um vínculo não exclui o insumo nem exige transferência. Grupo com histórico é inativado, preservando identidade e fotografias anteriores. Grupo sem membros elegíveis não pode originar nova execução; orientar a revisão da rotina afetada.

Uma execução contém um item único por insumo, compartilhado entre os grupos que o referenciam. O progresso por grupo reconhece o mesmo resultado, mas o geral deduplica. A interface pode mostrar uma referência de item já conferido nos outros grupos, sem abrir uma segunda medição independente.

```mermaid
flowchart TD
    G1[Grupo Pizzaria] --> M[Mussarela - item único]
    G2[Grupo Alto valor] --> M
    G1 --> T[Tomate]
    G1 --> C[Calabresa]
    G2 --> P[Parmesão]
    G2 --> F[Filé mignon]
    M --> E[Execução: 5 itens únicos]
    T --> E
    C --> E
    P --> E
    F --> E
```

Exemplo: se Pizzaria está 3/3 e Alto valor está 1/3 porque a mussarela já foi conferida, a execução está 3/5 (60%), e não 4/6. Grupos não representam estoque, localização ou saldo próprio.

### RF-03 — Rotinas recorrentes

Campos: nome, instruções, responsável padrão habilitado, modalidade, frequência, horário local, fuso, parâmetros de calendário e grupos ativos não vazios. Permitir criar grupo durante a configuração sem perder o formulário. Alterar ou pausar rotina afeta apenas programações futuras, não a composição, autoria ou instruções de execuções já iniciadas. Ocorrências previamente materializadas preservam sua identidade e devem ter política explícita de cancelamento ou reprogramação; nunca reescrever resultados históricos.

| Frequência | Comportamento recomendado para o acordo |
|---|---|
| Diária | Uma ocorrência por dia local programado. |
| Semanal | Um ou mais dias da semana escolhidos. |
| Quinzenal | A cada 14 dias a partir de uma data âncora; validar se a equipe prefere duas vezes por mês. |
| Mensal | Dia do mês escolhido; se inexistente, último dia válido do mês. |

Cada ocorrência recebe código e janela prevista únicos por rotina, com geração idempotente. Recomenda-se materialização por operação explícita de sincronização/início, sem infraestrutura dedicada inicialmente, desde que a visão geral consiga calcular ocorrências previstas e atrasadas sem duplicar contagens; validar limites de recuperação de agenda e tratamento de períodos longos. Não apagar ocorrências perdidas. Uma nova programação pode coexistir como programada enquanto a anterior estiver ativa; não iniciar uma segunda execução da mesma rotina antes de resolver a anterior. Rotinas pausadas não geram novas ocorrências; as existentes permanecem identificáveis. Responsável desativado exige substituição antes de executar. Feriados ou fechamento podem ser tratados com cancelamento justificado. Fuso, janela de atraso e geração são decisões a confirmar.

### RF-04 — Contagem avulsa

Admin ou estoquista pode iniciar conferência sob demanda por todos os insumos elegíveis, categorias, grupos ou itens específicos, sem criar rotina ou grupo. Apresentar resumo deduplicado antes de abrir, modalidade e responsável. Estoquista assume a própria execução; admin pode atribuir outro usuário habilitado. Impedir seleção vazia. Utilizar exatamente o mesmo fluxo de execução, conferência e conciliação das recorrentes.

```mermaid
flowchart LR
    R[Rotina recorrente] --> O1[Ocorrência programada]
    R --> O2[Outra ocorrência]
    A[Contagem avulsa] --> E[Execução]
    O1 --> E
    E --> I[Itens únicos e composição congelada]
```

## 4. Execução, medições e progresso

### RF-05 — Abertura e referência física

Ao iniciar, congelar composição, grupos, ordem, nomes, SKU, unidades e instruções relevantes. Preservar responsável padrão e responsável efetivo separadamente. Verificar elegibilidade dos itens e autorização do executor. Uma execução programada não é uma medição realizada; snapshots de composição e de estoque são conceitos distintos.

Cada rodada possui início e término, autor, versão do estoque de referência e medições. Orientar a equipe a suspender o uso físico daquele insumo durante sua conferência. A V1 não bloqueia todo o estoque nem garante detectar consumo não registrado. Detectar alterações registradas durante a rodada e após seu término até a aprovação; invalidar a referência afetada e solicitar nova rodada conforme seção 6.

A contagem cega é recomendada como padrão. A modalidade aberta pode ser escolhida na criação, conforme autorização. Não trocar a modalidade de uma rodada iniciada para revelar o saldo sem registrar nova decisão; uma recontagem cega não exibe diferenças nem saldo esperado.

### RF-06 — Medições físicas

Aceitar múltiplas parcelas de mercadoria distintas, quantidades não negativas, unidades compatíveis, embalagens cadastradas e, quando aplicável, lote, porção e saldo sem lote. Usar conversões e precisão do Inventory; guardar quantidade digitada, unidade, fator aplicado, equivalente na base e autor/data. Não inferir conversão entre grandezas sem equivalência explícita. Quantidades em g/ml respeitam a precisão vigente do motor; valores não representáveis devem ser recusados ou tratados por regra expressa no acordo, sem arredondamento silencioso.

| Exemplo: mussarela | Equivalente |
|---|---:|
| 2 caixas de 5 kg | 10 kg |
| 3 porções físicas distintas de 500 g | 1,5 kg |
| Quantidade avulsa de 500 g | 0,5 kg |
| **Total** | **12 kg (12.000 g)** |

Não somar uma porção já incluída no total de um lote, nem contar reserva como quantidade adicional. Para lotes controlados, componentes devem ser mutuamente exclusivos; o total deriva das partes. Lote desconhecido é registrado como ocorrência a investigar, não como lote sanitariamente válido criado automaticamente.

| Estado do item | Efeito |
|---|---|
| Pendente / vazio | Não contado; bloqueia envio. |
| Contado, inclusive zero explícito | Medição válida, desde que completa e sincronizada. |
| Excluído excepcionalmente | Admin informa justificativa e preserva registro; não gera ajuste nem marco para o item. |
| Em recontagem / conflitante | Resultado anterior preservado, mas não elegível para aprovação até resolução. |

### RF-07 — Persistência e progresso

Salvar automaticamente alterações válidas no servidor, com debounce, revisão de versão e controle de respostas fora de ordem. Mostrar Salvando, Salvo e Erro ao salvar. Só confirmar após resposta de sucesso. Se houver conflito de edição de dois usuários, rejeitar atualização desatualizada, apresentar o valor atual e permitir revisão consciente, sem sobrescrever silenciosamente. Não permitir envio com alterações pendentes; avisar antes de abandonar dados não persistidos. Recuperar valores confirmados ao recarregar. Não prometer operação offline; dados não enviados podem ser perdidos ao fechar a página.

Progresso geral = itens únicos validamente conferidos / itens únicos previstos e não excluídos. Exibir também quantidade original e excluída (ex.: 8/9 elegíveis, 1 excluído de 10 previstos). Para grupo sobreposto, calcular sobre seus itens elegíveis; uma referência compartilhada conta no grupo, mas não duplica o geral. Uma rodada com lotes incompletos não conta como finalizada. Recontagem ou conflito retira o item da condição de pronto até regularização. Se todos os itens forem excluídos, não permitir aprovação vazia; cancelar com justificativa.

### RF-08 — Envio, cancelamento e revisão

Executor envia para validação somente quando todos os itens elegíveis estão completos, sem escritas pendentes. Admin pode excluir excepcionalmente item inacessível ou não mensurável, com justificativa e efeito visível nos totais. Não preencher zero automaticamente. Cancelamento antes da aprovação exige motivo e preserva medições/eventos; não gera ajustes. Admin pode alterar responsável, sem reescrever autores anteriores. Reinício integral com limpeza de valores fica fora da V1; revisão e recontagem seletiva substituem essa operação.

## 5. Conferência, aprovação e conciliação

### RF-09 — Análise de divergências

Registrar saldo esperado e custo médio na referência válida da rodada. A V1 conservadora exige recontagem quando essa referência se tornar incompatível com o estoque atual. Para cada item, mostrar quantidade esperada, física, diferença assinada, percentual e valor estimado, além de pendências de alocação e vendas.

- Diferença = quantidade física − saldo esperado, na unidade base.
- Diferença percentual = diferença / saldo esperado × 100; se esperado = 0, exibir não aplicável.
- Valor estimado = diferença × custo médio de referência, com unidades compatíveis. Custo ausente/inadequado deve ser sinalizado, não tratado como zero fictício.
- Acuracidade por item = itens sem divergência total **e de componentes controlados** / itens validamente conferidos × 100; excluir itens dispensados e informar cobertura. Não aplicar tolerâncias implícitas.

| Insumo | Esperado | Físico | Diferença | Valor estimado |
|---|---:|---:|---:|---:|
| Carne (R$ 80/kg) | 10 kg | 8 kg | −2 kg | −R$ 160 |
| Queijo (R$ 40/kg) | 12 kg | 13 kg | +1 kg | +R$ 40 |
| Arroz | 20 kg | 20 kg | 0 | R$ 0 |

Faltas de R$ 160 e sobras de R$ 40 devem aparecer separadas; líquido −R$ 120 e acuracidade 1/3, se não houver divergências internas. Valores ilustrativos. Distinguir valor estimado, valor efetivamente movimentado, causa identificada e consumo de Vendas conciliado sem nova baixa. Diferença não equivale automaticamente a desperdício, lucro ou CMV.

### RF-10 — Recontagem

Admin solicita nova rodada por item, com motivo, autor e responsável. Preservar todas as rodadas e indicar qual é válida. Em recontagem, o executor não soma medições da rodada anterior às novas; refaz o conjunto físico do item, salvo futura regra de granularidade comprovadamente segura. Retornar apenas itens afetados à execução. Justificar toda divergência aprovada, admitindo causa não identificada; nunca obrigar a inventar uma causa.

### RF-11 — Aprovação

Admin analisa todas as diferenças, lotes, reservas, versões e vendas, confirma o corte operacional e aprova explicitamente. Recomenda-se aprovação integral, não por item isolado. No servidor, travar execução e insumos em ordem determinística, revalidar versões, autorização, cobertura de componentes e pendências, e coordenar Inventory e Sales em uma única transação. Falha em qualquer item implica nenhum efeito. Repetição da confirmação deve retornar o resultado existente ou conflito claro, nunca gravar novamente.

O motor existente registra ajustes assinados `stock_adjustment` com nova origem de Contagens e referência ao código/ID da execução. A proposta de custo para ajuste positivo é o custo médio vigente; se não houver custo válido, bloquear até tratamento explícito autorizado no Inventory. Ajustes negativos seguem custo médio e restrições de saldo. Não registrar compra fictícia nem perda sem evidência; não sobrescrever saldo. Sem divergência total ou interna, não criar lançamento de quantidade zero, mas guardar conciliação e marco quando elegível. Divergência interna de lote pode exigir operação própria no Inventory mesmo com diferença total zero (seção 6.3).

Após sucesso, invalidar consultas de Contagens, Inventory/Movimentações e Sales afetadas, e Production se seus dados derivados forem alterados. Histórico guarda referência e custo efetivamente usados.

```mermaid
sequenceDiagram
    actor A as Administrador
    participant C as Contagens
    participant I as Inventory
    participant S as Sales
    A->>C: Aprovar execução e decisões de conciliação
    C->>C: Autorizar e travar execução
    C->>I: Travar itens e revalidar versões e alocações
    C->>S: Revalidar pendências e cobertura temporal
    alt Conflito ou regra não satisfeita
        C-->>A: Recusa e orientação para resolver/recontar
    else Tudo válido
        C->>I: Aplicar ajustes rastreáveis
        C->>S: Registrar conciliações autorizadas sem nova baixa
        C->>C: Registrar resultado e concluir transação
        C-->>A: Resultado aprovado
    end
```

### RF-12 — Histórico, correções e estorno

Histórico filtrável por período, responsável e situação; mostrar códigos, origem da execução, composição, responsáveis, rodadas, referências temporais, quantidades, custos, justificativas, exclusões, movimentos e pendências conciliadas. Resultado concluído é imutável. Não editar diretamente quantidade histórica nem valor monetário apurado. Correções anteriores à aprovação são novas rodadas/eventos; depois dela, usar estorno integral seguro ou nova contagem corretiva vinculada ao original, conforme seção 6.5. Exportação não integra a V1.

## 6. Regras críticas de integração

### 6.1. Consistência temporal e movimentações concorrentes (REV-01)

Cada rodada começa com uma leitura consistente do saldo, custo, unidade, componentes e versão relevante do estoque. A referência deve detectar entradas, saídas, perdas, ajustes, estornos e alterações de lotes, porções, separações e reservas que afetem a conciliação, ainda que não alterem o saldo total. Não usar apenas o valor do saldo como versão: uma entrada seguida de saída pode produzir o mesmo total e ocultar a alteração.

No término da rodada, verificar a versão. Se houve alteração relevante entre início e término, invalidar a rodada para aprovação e solicitar recontagem. Repetir a verificação na submissão e sob os mesmos bloqueios usados na gravação do ajuste. Mudança relevante após término também exige nova conferência na V1. Não tentar compensar automaticamente movimentos pelo horário; isso fica para evolução futura. O operador deve coordenar a suspensão física do uso do insumo durante a conferência; o software não observa consumo não registrado.

Exemplo: às 08h10 o sistema registra 10 kg e o operador mede 8 kg; às 08h20 há uma saída de 2 kg. Comparar a medição antiga com o saldo de 8 kg às 09h00 esconderia a falta original. O físico seria 6 kg, se a saída ocorreu conforme registrada. O sistema identifica conflito, exige recontagem e só então aprova.

```mermaid
flowchart TD
    A[Iniciar rodada e capturar versão V] --> B[Medir todos os componentes]
    B --> C{Versão relevante mudou?}
    C -->|Sim| R[Invalidar rodada e solicitar recontagem]
    C -->|Não| D[Registrar resultado e referência]
    D --> E[Enviar para validação]
    E --> F[Travar execução e itens]
    F --> G{Versão ainda corresponde a V?}
    G -->|Não| R
    G -->|Sim| H[Verificar lotes, reservas e vendas]
    R --> A
```

### 6.2. Contagens simultâneas (REV-02)

Rotinas e grupos podem sobrepor insumos, mas recomenda-se permitir apenas uma rodada física ativa por empresa e insumo. A exclusividade é operacional e persistente, não um bloqueio prolongado de banco nem uma proibição de movimentações normais. Uma segunda execução pode existir e progredir em itens não conflitantes; para o item já em medição, informar a execução responsável e aguardar liberação. Liberar a exclusividade ao concluir, abandonar explicitamente, substituir ou cancelar a rodada; prever recuperação de rodadas abandonadas por admin, com auditoria. A aprovação posterior sempre revalida a referência, inclusive se outra execução foi concluída nesse intervalo. Dois ajustes sobre a mesma referência não podem ser aplicados simultaneamente; inclusive conciliações sem diferença devem revalidar o marco de vendas e a ordem de aprovação. Se a equipe preferir permitir medições simultâneas, a revalidação final continua obrigatória.

### 6.3. Lotes, porções, separações e reservas (REV-05)

Para insumos brutos ou de revenda sem controle de lote, conferir a quantidade consolidada. Para semi-preparados, conferir os componentes controlados: saldo sem lote, lotes conhecidos, porções/restante e quantidades separadas quando aplicável. Não somar saldo total do lote com seus componentes. Distinguir guardado, separado e vencido, de acordo com o modelo existente. Reserva é compromisso e pode se sobrepor à existência física; não é uma parcela adicional.

| Componente | Esperado | Contado | Diferença |
|---|---:|---:|---:|
| Lote A | 3 kg | 2 kg | −1 kg |
| Lote B | 5 kg | 6 kg | +1 kg |
| Lote C | 2 kg | 2 kg | 0 kg |
| **Total** | **10 kg** | **10 kg** | **0 kg** |

O item tem divergência interna apesar do total correto. O sistema não deve declará-lo conciliado nem criar uma saída genérica por PVPS que escolheria outro lote. O Inventory deve fornecer operação de conciliação que preserve a igualdade entre o saldo do livro-razão e sua composição, os vínculos das porções, os estados e a rastreabilidade. A representação técnica da correção interna (movimentos compensatórios ou mecanismo de alocação auditado) deverá ser decidida no acordo e especificada no módulo proprietário; nenhum lançamento vazio ou transferência fictícia deve ser gerado para contornar a regra.

| Cenário | Tratamento conservador recomendado |
|---|---|
| Falta em lote identificado | Corrigir especificamente o componente, respeitando vínculos e disponibilidade. |
| Sobra em lote conhecido | Confirmar identidade, origem, quantidade e validade; não aumentar lote sem autorização e suporte do Inventory. |
| Lote desconhecido | Registrar evidência; bloquear a conciliação do item até identificar ou adotar procedimento explícito de regularização. Nunca inventar validade. |
| Vencido ainda presente | Contar como existência física, preservar vencimento e indisponibilidade; descarte segue o fluxo próprio. |
| Quantidade separada divergente | Não baixar genericamente nem romper ligação com separação/OP; tratar o vínculo no fluxo proprietário antes de aprovar. |
| Físico inferior às reservas | Identificar OPs potencialmente afetadas; bloquear até tratamento explícito compatível com Inventory/Production. Não cancelar OP nem liberar reserva silenciosamente. |
| Porção fracionada ou restante | Aplicar quantidade real e preservar o estado/identidade da porção conforme regras do Inventory. |

Enquanto o contrato seguro de ajuste de componentes não existir, a V1 pode registrar a contagem e sua conferência, mas não pode aprovar a conciliação incompatível. O lote de conciliação só fica completo quando essas situações têm tratamento aprovado e testado.

### 6.4. Vendas, lançamentos atrasados e marco por insumo (REV-03, REV-04)

A documentação de Sales registra consumo solicitado, efetivamente baixado e pendente por insumo e lançamento. A resolução atual baixa saldo disponível, do lançamento mais antigo para o mais novo. Isso é apropriado antes de uma conciliação, mas pode causar nova baixa de consumo já refletido no físico.

**Caso A — Pendência já conhecida.** Saldo registrado 5 kg; físico 10 kg por recebimento não registrado. Vendas consomem 7 kg; o sistema baixa 5 e deixa 2 pendentes. A contagem encontra 3 kg e ajusta de 0 para 3 kg. Se a pendência de 2 kg for resolvida posteriormente por uma nova baixa, o sistema ficará com 1 kg embora existam 3 kg.

**Caso B — Venda ainda não importada.** Segunda: saldo registrado 10 kg e consumo real 4 kg não lançado. Terça: contagem encontra 6 kg e concilia. Quarta: importação da venda de segunda tenta baixar 4 kg novamente; saldo incorreto 2 kg. Recebimentos, perdas e outras movimentações retroativas também podem gerar duplicação ou incompatibilidade.

```mermaid
flowchart TD
    A[Consumo ocorrido antes da conferência] --> B{Venda já lançada?}
    B -->|Sim| C[Identificar pendência de Sales]
    B -->|Não| D[Identificar lançamento atrasado ao importar]
    C --> E{Cobertura comprovada por item e período?}
    D --> E
    E -->|Sim| F[Conciliação registrada sem nova baixa da parcela coberta]
    E -->|Não ou incerto| G[Bloquear efeito conflitante e exigir resolução explícita]
    E -->|Parcela posterior ou não coberta| H[Aplicar fluxo normal quando comprovado]
    F --> I[Preservar histórico e vínculos]
    H --> I
```

**Política recomendada para a V1:**

1. Antes da aprovação, mostrar estado das vendas e pendências, inclusive alertas de saldo desatualizado. Solicitar confirmação administrativa de que as movimentações anteriores relevantes foram registradas; essa declaração não substitui verificações nem prova ausência de vendas omitidas.
2. Criar referência de conciliação por insumo efetivamente contado e aprovado, inclusive quando a diferença física for zero. Guardar início/fim da rodada, versão, data de aprovação e cobertura declarada. Não criar marco para item excluído ou execução cancelada.
3. Conciliar pendência anterior sem nova baixa apenas para a quantidade explicitamente comprovada e autorizada como já refletida no físico. Preservar saldo pendente original, parcela conciliada, documento de venda, execução, autor, justificativa e datas. Não fechar pendências automaticamente apenas por serem antigas.
4. Na confirmação de uma venda posterior, comparar o período de consumo por insumo com seus marcos válidos. Se houver sobreposição temporal potencialmente coberta, não aplicar baixa cega. Se o arquivo não discrimina quantidade por data e atravessa o marco, exigir separação ou tratamento manual verificável; não dividir proporcionalmente por suposição.
5. Quando a cobertura for incerta, bloquear a aprovação/baixa conflitante e orientar tratamento prévio. O fluxo normal de Sales permanece para parcelas comprovadamente posteriores ou não contempladas. Essa verificação deve existir também nas rotas de resolução de pendências; não apenas na interface de Contagens.
6. Definir no acordo o tratamento de registros atrasados não oriundos de Sales. Onde não houver informação de data efetiva, instruir o operador a identificar a origem e impedir que uma regularização conhecida replique o ajuste; não alegar que o sistema detecta automaticamente eventos que desconhece.
7. Manter separados consumo teórico de vendas, consumo efetivamente lançado, parcela conciliada sem nova baixa, ajustes físicos e reavaliações. A conciliação não deve inventar movimentação financeira nem permitir dupla contabilização em futuros relatórios de CMV. O tratamento contábil completo requer acordo e relatório próprio.

A V1 exige segurança e tratamento explícito, não reconciliação automática generalizada. Contratos de Sales e Inventory deverão ser ampliados nos módulos donos. Não habilitar a aprovação financeira/quantitativa enquanto a política para vendas atrasadas e seus estornos não estiver efetivamente suportada.

### 6.5. Estorno e correção após aprovação (REV-06)

| Operação | Quando | Efeito |
|---|---|---|
| Cancelar | Antes de aprovar | Encerrar sem efeitos de estoque; preservar motivo e medições. |
| Recontar | Antes de aprovar ou diante de conflito | Nova rodada; preserva anteriores. |
| Estornar | Após concluir, se seguro | Reversão integral da conciliação, rastreada pelo documento de origem. |
| Contagem corretiva | Quando é necessário conferir novamente ou estorno é inseguro | Nova execução vinculada à original, sem apagar resultados prévios. |

Admin fornece senha própria e justificativa, conforme precedente de Transactions/Sales. O servidor verifica saldo não negativo, movimentos já revertidos, consumo posterior de lote/porção, separações, reservas, dependências de OP, marcos de conciliação posteriores e vínculos de Sales (inclusive pendências parcialmente conciliadas ou vendas já estornadas). Recomenda-se bloquear conservadoramente a reversão quando existir dependência posterior que o sistema não possa desfazer de maneira segura. Não estornar linha avulsa originada de Contagens pela interface de Movimentações. Reverter o conjunto e recalcular custo pelo mecanismo proprietário, sem editar o original. Reabrir pendências ou invalidar marcos somente mediante regra transacional que não gere dupla baixa ou dupla reversão; se houver conflito, recusar estorno integral e explicar o motivo. Estornos de vendas dependentes também precisam consultar a política de conciliação antes de modificar estoque. Uma nova contagem corretiva não desfaz automaticamente lançamentos históricos nem resolve pendências anteriores por si só.

## 7. Entidades e relacionamentos

O modelo abaixo descreve responsabilidades conceituais. Não implica obrigatoriamente uma tabela para cada entidade; nomes e esquema físico serão determinados nas specs.

| Entidade proposta | Dados e responsabilidades |
|---|---|
| `StockCountGroup` | Empresa, código, nome normalizado, descrição, estado, auditoria. |
| `StockCountGroupItem` | Grupo, insumo, posição; par único. |
| `StockCountRoutine` | Empresa, código, nome, instruções, modalidade, calendário, fuso, responsável padrão, estado. |
| `StockCountRoutineGroup` | Associação de rotina a grupo, ordem estável; par único. |
| `StockCountExecution` | Empresa, rotina opcional, código, janela prevista, modalidade, status, responsável efetivo, datas e instruções congeladas. |
| `StockCountExecutionGroup` | Grupo e composição histórica da ocorrência, inclusive ordem e nome. |
| `StockCountItem` | Execução, insumo, snapshots, situação, exclusão justificada, rodada válida e resultado consolidado. |
| Associação item–grupo na execução | Permite resultado compartilhado entre grupos e preserva composição histórica. |
| `StockCountRound` | Item, número, início/fim, versões, saldo/custo de referência, autor, motivo e situação. |
| `StockCountMeasurement` | Rodada, quantidade informada, unidade, fator, quantidade base, componente físico, referências aplicáveis, autor e data. |
| `StockCountReconciliation` | Aprovação, snapshots finais, autor, justificativas, marcos por item, ajustes e eventual reversão. |
| `StockCountSalesReconciliation` | Vínculo auditável entre item conciliado e consumo/pendência de Sales, quantidade coberta, evidência e estado de reversão. O módulo Sales permanece proprietário do estado da pendência. |
| `StockCountEvent` | Ações de autoria, reatribuição, exclusão excepcional, conflito, cancelamento, recontagem, aprovação e estorno. |

```mermaid
erDiagram
    COMPANY ||--o{ COUNT_GROUP : possui
    COMPANY ||--o{ COUNT_ROUTINE : possui
    COMPANY ||--o{ COUNT_EXECUTION : possui
    COUNT_GROUP ||--|{ GROUP_ITEM : organiza
    INVENTORY_ITEM ||--o{ GROUP_ITEM : integra
    COUNT_ROUTINE ||--|{ ROUTINE_GROUP : seleciona
    COUNT_GROUP ||--o{ ROUTINE_GROUP : reutilizado
    COUNT_ROUTINE o|--o{ COUNT_EXECUTION : origina
    COUNT_EXECUTION ||--o{ EXECUTION_GROUP : fotografa
    COUNT_EXECUTION ||--|{ COUNT_ITEM : inclui
    INVENTORY_ITEM ||--o{ COUNT_ITEM : referencia
    EXECUTION_GROUP ||--|{ EXECUTION_GROUP_ITEM : agrupa
    COUNT_ITEM ||--o{ EXECUTION_GROUP_ITEM : compartilhado
    COUNT_ITEM ||--o{ COUNT_ROUND : recebe
    COUNT_ROUND ||--o{ MEASUREMENT : registra
    INVENTORY_PACKAGE o|--o{ MEASUREMENT : converte
    INVENTORY_LOT o|--o{ MEASUREMENT : identifica
    INVENTORY_PORTION o|--o{ MEASUREMENT : detalha
    COUNT_EXECUTION ||--o| RECONCILIATION : aprovada_por
    RECONCILIATION ||--o{ SALES_RECONCILIATION : vincula
    COUNT_ITEM ||--o{ SALES_RECONCILIATION : cobre
    SALE_SHORTFALL o|--o{ SALES_RECONCILIATION : contempla
    COUNT_ITEM ||--o{ STOCK_MOVEMENT : origina
    COUNT_EXECUTION ||--o{ COUNT_EVENT : audita
    USER ||--o{ COUNT_EVENT : pratica
    USER ||--o{ MEASUREMENT : registra
```

Cardinalidades representam o modelo lógico, não FKs obrigatórias entre módulos. `SALE_SHORTFALL` é conceitual; um vínculo também pode referenciar parcela de consumo atrasado que não era pendência. Rotina avulsa não existe: a execução avulsa tem referência nula à rotina. Uma execução pode não possuir grupos (avulsa por insumo/categoria). Uma rodada só pode ser considerada completa após medição explícita; zero é medição válida.

### 7.1. Invariantes de relacionamento

- Isolamento por empresa em todas as referências e operações; código não reutilizado, no escopo definido pelo acordo.
- Unicidade de item por execução e insumo; de grupo–insumo; de rotina–grupo; de ocorrência por rotina/janela; de aprovação efetiva por execução.
- Ordem dos membros e grupos é estável; resultado compartilhado não replica medições.
- Uma rodada válida por item para aprovação; todas as anteriores permanecem consultáveis conforme permissão.
- Vínculos de ajustes e reversões usam origem e referência, não exigem dependência inversa de Inventory para Contagens.
- Snapshots preservam dados da época; referências atuais não reescrevem histórico.

### 7.2. Ciclo de vida do catálogo (REV-13)

| Mudança em Inventory | Efeito recomendado |
|---|---|
| Renomear insumo ou alterar categoria | Atualizar seleção futura; preservar snapshot de execução aberta e histórica. |
| Inativar | Impedir novas inclusões; sinalizar execução aberta e exigir resolução antes da aprovação. |
| Excluir | Proteger registros históricos, observando restrição existente a insumos recém-criados. Decidir entre impedir exclusão quando referenciado ou preservar referência histórica por snapshot seguro; não excluir em cascata resultados de Contagens. |
| Trocar unidade base | A regra atual é restrita a recém-criados; acrescentar proteção para contagens abertas/históricas incompatíveis. Não reinterpretar quantidade antiga na nova grandeza. |
| Alterar fator de embalagem | Preservar fator histórico; verificar compatibilidade da rodada aberta e solicitar revisão quando necessário. |
| Inativar/excluir embalagem | Não perder evidência histórica; respeitar proteção de uso e snapshot do fator. |
| Criar novo insumo ou semi-preparado | Não exigir grupo; seleção geral futura inclui itens elegíveis. |

## 8. Cargos e permissões

Reutilizar os papéis de admin, estoquista e cozinheiro. Não criar novo cargo. A matriz é proposta para Contagens; não revoga permissões existentes em outros módulos.

| Ação | Admin | Estoquista | Cozinheiro (V1) |
|---|:---:|:---:|:---:|
| Consultar visão geral e rotinas | Sim | Sim | Não |
| Gerenciar grupos e rotinas | Sim | Não | Não |
| Iniciar avulsa | Sim | Sim, própria | Não |
| Executar e editar medição atribuída | Sim | Sim | Não |
| Revisar medição de outro responsável | Sim, com autoria | Não | Não |
| Alterar responsável | Sim | Não | Não |
| Solicitar recontagem | Sim | Não | Não |
| Realizar recontagem atribuída | Sim | Sim | Não |
| Enviar para validação | Sim | Sim, atribuída | Não |
| Excluir item excepcionalmente | Sim, justificado | Não | Não |
| Cancelar antes de aprovar | Sim, justificado | Própria atribuída, justificado | Não |
| Consultar divergências e valores | Sim | Sim, conforme etapa e modalidade | Não |
| Aprovar ajustes e conciliar vendas | Sim | Não | Não |
| Estornar | Sim, senha e justificativa | Não | Não |
| Consultar histórico | Sim | Sim, conforme restrições | Não |

**Administrador:** gerencia planejamento, atribuições, conflitos e validação. Pode executar quando necessário. Responsável pela decisão de ajuste e pelos efeitos em Sales.  
**Estoquista:** confere fisicamente, registra e revisa suas execuções, reconta e encaminha para aprovação; não pode aprovar nem substituir medições alheias silenciosamente.  
**Cozinheiro:** mantém suas funções atuais; participação em contagem atribuída e aparelho operacional ficam para versão posterior, sem acesso a custos nem aprovação.

Atribuição e papel são verificações diferentes. A autoria provém da sessão autenticada; reatribuir não reescreve autoria. Funcionário desativado preserva histórico, mas não pode continuar; exigir substituição habilitada. Aplicar as mesmas regras na API e na UI.

### 8.1. Visibilidade por etapa

| Etapa | Saldo esperado e diferenças | Custos |
|---|---|---|
| Preenchimento cego | Ocultos na tela e na API de execução | Ocultos quando permitiriam inferir saldo |
| Preenchimento aberto | Visíveis a perfis autorizados | Conforme perfil e finalidade |
| Validação gerencial | Visíveis ao admin; estoquista pode consultar resultado após envio, sem alterar | Conforme perfil |
| Recontagem cega | Ocultos no fluxo e payload de medição | Ocultos se revelarem referência |
| Histórico concluído | Visíveis conforme permissão | Conforme perfil |

Contagem cega reduz indução no fluxo; não garante desconhecimento do saldo, pois o estoquista já pode consultar Estoque. Recomenda-se manter os ajustes manuais atualmente permitidos ao estoquista; Contagens é um fluxo adicional de governança, e qualquer ajuste manual conflitante dispara revalidação. Mudança global de permissão exige decisão própria.

## 9. Ciclo de vida e interfaces

```mermaid
stateDiagram-v2
    [*] --> Programada: ocorrência recorrente
    [*] --> Rascunho: avulsa
    Programada --> EmAndamento: iniciar
    Rascunho --> EmAndamento: iniciar
    EmAndamento --> AguardandoValidacao: enviar
    AguardandoValidacao --> EmAndamento: solicitar recontagem ou conflito
    AguardandoValidacao --> Concluida: aprovar atomicamente
    Programada --> Cancelada: cancelar
    Rascunho --> Cancelada: cancelar
    EmAndamento --> Cancelada: cancelar
    AguardandoValidacao --> Cancelada: cancelar
    Concluida --> Estornada: estorno integral seguro
    Cancelada --> [*]
    Estornada --> [*]
```

| Estado | Regra |
|---|---|
| Programada | Ocorrência futura/atrasada ainda não iniciada. |
| Rascunho | Avulsa em preparação. |
| Em andamento | Execução física e recontagens; sem alteração de saldo. |
| Aguardando validação | Medições enviadas; admin avalia. Não é conclusão. |
| Concluída | Conciliação aprovada, com ou sem ajustes quantitativos. Imutável. |
| Cancelada | Encerrada antes de aprovar; histórico preservado. |
| Estornada | Conciliação revertida de maneira autorizada; original permanece. |

Atraso, conflito, sincronização pendente e recontagem são condições de execução/item, não novos estados terminais. Uma execução não fica concluída apenas por alcançar 100% de preenchimento. Durante recontagem, o fluxo retorna à execução e mantém os demais itens válidos até nova checagem.

### 9.1. Navegação proposta

```mermaid
flowchart TD
    V[Visão Geral de Contagens] --> G[Gerenciar grupos]
    G --> GE[Criar / editar grupo]
    V --> R[Criar / editar rotina]
    R --> GE
    V --> A[Nova contagem avulsa]
    V --> D[Detalhes da rotina ou execução]
    D --> P[Progresso]
    P --> M[Preencher / revisar grupo ou item]
    M --> P
    P --> C[Conferência e validação]
    C --> M
    C --> H[Resultado e histórico]
    V --> H
    H --> E[Estorno ou nova contagem corretiva]
```

| Interface | Conteúdo principal |
|---|---|
| Visão Geral | Indicadores, rotinas e execuções, pesquisa/filtros, Nova Rotina, Nova Contagem, Gerenciar Grupos (admin). |
| Grupos | Busca, categoria, seleção ordenada, vínculos e inativação. |
| Rotina | Identificação, instruções, calendário, responsável, modalidade, grupos e total único. |
| Avulsa | Seleção direta por itens/categorias/grupos/geral, responsável, modalidade e revisão. |
| Detalhes | Configuração, ocorrência prevista/ativa, responsável, histórico. |
| Progresso | Itens únicos, grupos, estados, pendências, conflitos, recontagens, sincronização e envio. |
| Medição | Quantidades múltiplas, unidades/embalagens, componentes de lote, zero explícito, feedback de gravação. |
| Conferência | Esperado/físico, faltas/sobras, custos, causas, conflitos, exclusões, pendências de vendas, solicitar recontagem e aprovar. |
| Resultado | Histórico imutável, cobertura, valores, documentos de origem e ações autorizadas de correção. |

Preservar a feature `stock-count`, a rota existente e o padrão visual do RistoApp (sidebar, breadcrumb, tabelas, indicadores, diálogos e componentes compartilhados). Os PDFs descrevem desktop; responsividade em celular/tablet é recomendação adicional. Diagramas representam fluxo e modelo, não layout final aprovado.

## 10. Escopo por versão e requisitos originais

A V1 é dividida em dois lotes internos. O núcleo operacional pode ser desenvolvido e testado sem efeitos sobre o estoque. A conciliação somente é habilitada após validação dos contratos e invariantes. A V1 completa requer os dois lotes; entregar apenas o núcleo não equivale a entregar conciliação completa. Nenhuma promessa de conclusão em uma semana é feita sem estimativa técnica.

| Área / funcionalidade | Primeira versão — núcleo | Primeira versão — conciliação | Adiar para próxima versão |
|---|:---:|:---:|:---:|
| Visão geral, indicadores operacionais, busca e filtros | Sim | | |
| Grupos opcionais/múltiplos e ordenação | Sim | | |
| Rotinas recorrentes, pausa, edição e agenda | Sim | | |
| Contagens avulsas | Sim | | |
| Responsável, autoria e permissões | Sim | | |
| Contagem cega/aberta | Sim | | |
| Unidades, embalagens e medições múltiplas | Sim | | |
| Contagem física discriminada por lote/porção | Sim | | |
| Salvamento automático e conflitos de edição | Sim | | |
| Progresso, histórico, cancelamento e exclusão justificada | Sim | | |
| Conferência de diferenças e recontagem | Sim | | |
| Exclusividade operacional e detecção de conflitos de estoque | Sim | Revalidar na aprovação | |
| Aprovação integral e ajustes pelo livro-razão | | Sim | |
| Conciliação de lotes, porções, separações e reservas | | Sim | |
| Conciliação explícita de Sales e proteção contra lançamentos atrasados | | Sim | |
| Estorno integral seguro e contagem corretiva | | Sim | |
| Notificações externas e lembretes automáticos | | | Sim |
| Exportação PDF/Excel, individual e em lote | | | Sim |
| Copiar link de execução (atalho dedicado) | | | Sim |
| Reinício integral com limpeza de medições | | | Sim, se justificado |
| Fornecedor como filtro | | | Sim, se houver integração disponível |
| Cozinheiro e dispositivo operacional/PIN | | | Sim |
| Distribuição de tarefas entre múltiplos operadores | | | Sim |
| QR Code na conferência | | | Sim |
| Contagem por locais físicos | | | Sim |
| Tolerâncias configuráveis, análises avançadas de acuracidade | | | Sim |
| Relatório completo de CMV real | | | Sim |
| Conciliação automática de movimentos pelo tempo | | | Sim |
| Funcionamento offline | | | Sim, sujeito a arquitetura própria |

### 10.1. Rastreabilidade dos quatro PDFs

| Origem | Manter / adaptar | Adiar / substituir |
|---|---|---|
| VG-01–10 (Visão Geral) | Todos: indicadores, busca, filtros, tabela, navegação e estados; acrescentar avulsas e validação. | RN-VG-01/02: substituir exclusividade por deduplicação; manter isolamento e história. |
| CR-01–10 (Rotinas) | Cadastro, instruções, responsável, agenda, grupos, seleção, edição e preservação histórica. | CR-11: notificações externas; RN-CR-01: incluir avulsa; RN-CR-02/04: vínculo opcional/múltiplo. |
| GI-01–12 (Grupos) | Cadastro, busca, seleção, ordenação acessível, edição/inativação, snapshots e par único. | GI-04: retirar fornecedor na V1; GI-08 e RN-GI-02/05: remover transferência obrigatória; manter remoção sem excluir insumo. |
| EC-01–13 (Execução) | EC-01–04, 06–09, 11–12: detalhes, progresso, responsável, medição, autosave, revisão, envio e cancelamento, histórico. Ampliar medição, incluir conciliação e recontagem. | EC-05 copiar link; EC-10 reinício integral; exportação de EC-12; EC-13 substituir edição histórica por estorno/correção rastreável. |

Regras eliminadas ou reformuladas: obrigatoriedade e exclusividade global de grupo; proibição de avulsas; limitação a uma única medição; término sem possibilidade de conciliação; edição direta de quantidade histórica ou monetária. Mantêm-se a ausência de efeitos em cadastro/planejamento/preenchimento, a distinção entre categorias e grupos, a autoria e a preservação do histórico.

## 11. Requisitos não funcionais e critérios de aceite

| ID | Requisito | Critério verificável |
|---|---|---|
| RNF-01 | Atomicidade | Falha em qualquer ajuste ou conciliação impede a gravação de todos os efeitos do documento. |
| RNF-02 | Idempotência | Repetição de abertura programada, aprovação e estorno não gera duplicação. |
| RNF-03 | Concorrência | Versões, bloqueios determinísticos e revalidação impedem aprovação sobre referência obsoleta e edição perdida. |
| RNF-04 | Precisão | Usar decimais exatos, conversões e arredondamentos do Inventory; preservar fator e custo histórico. |
| RNF-05 | Segurança | Isolamento por empresa, papel, atribuição, visibilidade cega e reautenticação de estorno aplicados no servidor. |
| RNF-06 | Rastreabilidade | Eventos, autoria, rodadas e referências a movimentos e vendas permanecem consultáveis. |
| RNF-07 | Persistência | Progresso confirmado sobrevive a recarga; falha não exibe sucesso fictício. |
| RNF-08 | Integridade | Saldo não negativo, alocações coerentes, validade preservada e reservas tratadas explicitamente. |
| RNF-09 | Usabilidade | Interface responsiva, estados vazios/erros claros, controles acessíveis, sem duplicar componentes existentes. |
| RNF-10 | Desempenho | Paginar históricos, evitar consulta por item em listas extensas e medir carga representativa antes de fixar metas. |
| RNF-11 | Compatibilidade | Respeitar contratos de módulos, envelope da API, migrations e padrões de cache; não alterar regras existentes silenciosamente. |

### 11.1. Cenários mínimos de aceite

Os cenários abaixo são requisitos de verificação futura, não testes já executados.

| ID | Cenário | Resultado esperado |
|---|---|---|
| T01 | Mesmo insumo em dois grupos | Um item único, resultado compartilhado e progresso geral deduplicado. |
| T02 | Registrar zero | Item considerado conferido, sujeito à completude dos componentes. |
| T03 | Campo vazio | Envio bloqueado; somente exclusão excepcional por admin com motivo dispensa o item. |
| T04 | Movimento durante rodada ou antes da aprovação | Referência invalidada, recontagem requerida; nenhum ajuste indevido. |
| T05 | Duas execuções do mesmo insumo | Segunda rodada ativa impedida; aprovação concorrente revalida versão e marco. |
| T06 | Venda anterior importada após conciliação | Parcela potencialmente coberta não sofre baixa automática; resolução explícita. |
| T07 | Pendência de Sales comprovadamente refletida no físico | Conciliar apenas parcela autorizada, sem nova baixa, com vínculo histórico. |
| T08 | Venda com período atravessando marco | Exigir discriminação ou tratamento verificável; não estimar por proporção. |
| T09 | Total correto e lotes divergentes | Identificar conflito interno; só concluir com operação segura de componentes. |
| T10 | Físico inferior a reservas | Sinalizar OPs, bloquear conciliação até tratamento explícito; nenhuma OP cancelada silenciosamente. |
| T11 | Vencido ou lote desconhecido | Preservar indisponibilidade/validade; não inventar lote; tratar pendência. |
| T12 | Estorno com consumo posterior | Bloquear se inviável; preservar histórico e orientar contagem corretiva. |
| T13 | Editar rotina/grupo com execução aberta | Composição e instruções já congeladas não mudam. |
| T14 | Alterar fator de embalagem após medição | Histórico conserva fator original; rodada aberta revalidada. |
| T15 | Aprovação confirmada e resposta perdida | Reenvio não duplica ajustes; cliente recupera estado real. |
| T16 | Estoquista tenta aprovar via API | Recusa de autorização sem efeitos. |
| T17 | Responsável desativado | Preservar autoria; exigir substituição autorizada. |
| T18 | Dois usuários editam mesma medição | Rejeitar versão obsoleta; permitir revisão consciente. |
| T19 | Acesso de outra empresa | Nenhum dado ou efeito cruzado. |
| T20 | Saldo esperado zero e físico positivo | Percentual não aplicável; valor só se custo válido; não inventar custo. |
| T21 | Movimento que volta ao mesmo saldo | Detectar alteração pela versão e não apenas pela quantidade final. |
| T22 | Contagem sem diferenças | Concluir sem movimento vazio; registrar marco elegível e histórico. |
| T23 | Falha em último ajuste de uma execução | Nenhum ajuste, marco ou vínculo Sales parcialmente efetivado. |
| T24 | Contagem cega consultada diretamente na API | Payload não revela saldo/diferenças/custos indutores durante execução. |
| T25 | Rotina atrasada e nova ocorrência prevista | Preservar a atrasada, sem duplicar nem abrir segunda execução ativa da mesma rotina. |
| T26 | Exclusão de todos os itens | Não aprovar execução vazia; orientar cancelamento justificado. |
| T27 | Estorno de venda vinculada a contagem | Impedir reversão conflitante até regra segura; nenhum efeito duplicado. |
| T28 | Insumo inativado ou unidade alterada durante execução | Sinalizar incompatibilidade, bloquear ou exigir resolução conforme regra aprovada. |
| T29 | Duplo clique em estorno | Uma única reversão efetiva, histórico preservado. |
| T30 | Reinício de navegador durante autosave | Recuperar registros confirmados; não representar valores não gravados como salvos. |
| T31 | Lote contado por porção e total simultaneamente | Impedir dupla contabilização do mesmo componente. |
| T32 | Duas conciliações sem ajuste sobre o mesmo item | Ordenar marcos e revalidar vínculos; não conciliar a mesma parcela de Sales duas vezes. |

### 11.2. Condições de liberação

O núcleo operacional deve passar por testes de grupos, rotina, execução, autorização, persistência e histórico, sem alteração do saldo. Para liberar conciliação, exigir também testes de integração com livro-razão, Sales e alocações, incluindo concorrência real, falha transacional e reenvio. Não habilitar somente ajustes de saldo bruto como substituto da integração completa prevista para a V1. Testes de UI e API devem cobrir estados de carregamento, erro e acesso indevido.

## 12. Decisões para o acordo e organização documental

A equipe deve discutir cada decisão separadamente. As recomendações abaixo são a posição inicial da proposta, não decisões unilateralmente aprovadas. Quando houver divergência, registrar alternativas, justificativa, decisão aceita e impacto nas specs proprietárias.

| ID | Tema | Alternativas / recomendação inicial |
|---|---|---|
| D01 | Formas de contagem | Apenas recorrentes ou ambas; recomendar recorrente + avulsa no mesmo fluxo. |
| D02 | Grupos | Exclusivos obrigatórios, opcionais exclusivos ou opcionais múltiplos; recomendar múltiplos e progresso compartilhado. |
| D03 | Agenda | Geração dedicada ou sob demanda; recomendar materialização idempotente explícita, política de atraso, fuso, mês curto e quinzenal a confirmar. |
| D04 | Modalidade | Apenas cega, aberta ou escolha; recomendar cega padrão com opção aberta autorizada. |
| D05 | Aprovação | Registro sem ajuste, aprovação por item ou integral; recomendar envio separado e aprovação integral, com exclusão excepcional justificada antes. |
| D06 | Concorrência | Bloqueio global, recontagem ou compensação temporal; recomendar recontagem conservadora e uma rodada ativa por insumo. |
| D07 | Lotes e reservas | Ajuste genérico ou por componentes; recomendar conciliação discriminada, bloqueio de conflitos não resolvidos e operação proprietária segura. |
| D08 | Sales | Baixa normal, fechamento automático ou conciliação comprovada; recomendar marco por insumo e tratamento explícito, inclusive importações atrasadas, períodos mistos e reversões. |
| D09 | Correção | Edição direta, estorno por linha ou integral; recomendar estorno integral seguro e contagem corretiva quando inviável. |
| D10 | Papéis | Definir gestor, executor, revisão e aprovação; recomendar admin aprova, estoquista executa, cozinheiro fora da V1, sem revogar ajuste manual existente. |

D03 deve fechar a política de geração e materialização, agenda perdida e fuso; D06 deve fechar versão relevante e recuperação de rodada abandonada; D07 deve especificar a operação de alocação com total zero, validade e tratamento de reserva; D08 deve fechar a prova de cobertura, efeitos financeiros, lançamentos retroativos e dependências de estorno; D09 deve definir restrições de reversão e proteção de custo. D05 e D10 devem resolver visibilidade durante revisão e exclusão excepcional. Essas questões são condições de implementação segura, não detalhes dispensáveis.

### 12.1. Organização proposta no repositório

Conforme o padrão de `.agent/docs/README.md` e `.agent/specs/README.md`, manter documentos de visão como anexos e registrar decisões numeradas aprovadas em `ACORDO.md`. ADRs documentam alterações de premissas; specs autocontidas referenciam as decisões e têm critérios de aceite e testes. O nome `stock-count` é sugerido por já existir na feature frontend, sujeito a confirmação do padrão backend.

```text
.agent/
├── docs/
│   └── stock-count/
│       ├── README.md
│       ├── ACORDO.md
│       ├── anexos/
│       │   └── RistoApp_Contagens_Proposta_Funcional_v2.md
│       ├── adr/
│       ├── learn/
│       ├── SUMMARY.md       # após implementação
│       └── CHANGELOG.md     # conforme conclusão de specs
└── specs/
    └── stock-count/
        ├── README.md
        ├── ROTEIRO-IMPLEMENTACAO.md
        └── SPEC-NN-TEMA-STOCK-COUNT.md
```

Mudanças em Inventory, Transactions, Sales, Auth, Production ou componentes compartilhados devem ser descritas nas specs dos módulos donos, conforme suas responsabilidades. Evitar dependência inversa e duplicação de motor. Usar `public.py` para contratos entre módulos, camadas router/service/repository/model, transações coordenadas e migrações compatíveis. No frontend, seguir componentes compartilhados, rotas e convenções já documentados; nenhuma alteração visual definitiva é inferida dos diagramas.

Ordem sugerida (não é ainda roteiro de specs): acordo → fundação e autorização → grupos/rotinas → execução/medições → interfaces/progresso/conferência → contratos de conciliação Inventory/Sales → aprovação/estorno → verificação ponta a ponta e documentação de conclusão. A ordem definitiva depende de dependências aprovadas e estimativa técnica.

## 13. Referências e controle de revisão

### 13.1. Fontes

Documentação funcional original da equipe, 19/11/2026:

- `01_RistoApp_Contagem_Visao_Geral_Detalhada.pdf` — VG-01 a VG-10 e RN-VG, páginas 1–4.
- `02_RistoApp_Contagem_Criar_Rotina_Detalhada.pdf` — CR-01 a CR-11 e RN-CR, páginas 1–5.
- `03_RistoApp_Contagem_Grupos_de_Insumos_Detalhado.pdf` — GI-01 a GI-12 e RN-GI, páginas 1–5.
- `04_RistoApp_Contagem_Progresso_Historico_Detalhado.pdf` — EC-01 a EC-13, páginas 1–5.
- `RistoApp_Contagens_Proposta_Funcional.docx` — versão 0.1, reaberta para esta revisão; discussão e revisão crítica de 24/11/2026.

Documentação do repositório privado consultada nas etapas anteriores (branch `main`):

- [Inventory — SUMMARY](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/inventory/SUMMARY.md) e [README](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/inventory/README.md).
- [Transactions — SUMMARY](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/transactions/SUMMARY.md) e [README](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/transactions/README.md).
- [Production — SUMMARY](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/production/SUMMARY.md) e [ACORDO-LOTES](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/production/ACORDO-LOTES.md).
- [Sales — SUMMARY](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/sales/SUMMARY.md), [ACORDO](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/sales/ACORDO.md) e [README](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/sales/README.md).
- [Team — README](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/team/README.md) e [Operational — SUMMARY](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/operational/SUMMARY.md).
- [Arquitetura backend](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/rules/backend-architecture.md), [padrão de docs](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/docs/README.md) e [padrão de specs](https://github.com/dzim-almeida/ristoapp/blob/main/.agent/specs/README.md).

### 13.2. Mapa das 17 revisões

| Revisão | Atualização incorporada | Seção |
|---|---|---|
| REV-01 | Intervalo e versão por rodada | 4, 6.1 |
| REV-02 | Contagens simultâneas | 6.2 |
| REV-03 | Vendas atrasadas e marco por insumo | 6.4 |
| REV-04 | Divergência física/financeira não é desperdício | 5, 6.4 |
| REV-05 | Divergências internas de lotes e alocações | 6.3 |
| REV-06 | Restrições de estorno e correção | 6.5 |
| REV-07 | Grupos sobrepostos e progresso compartilhado | 3, 4 |
| REV-08 | Recorrências e atrasos | 3 |
| REV-09 | Exclusão excepcional de item | 4 |
| REV-10 | Conflito de edição | 4 |
| REV-11 | Visibilidade de contagem cega | 4, 8 |
| REV-12 | Entidades, associações e cardinalidades | 7 |
| REV-13 | Ciclo de vida do catálogo | 7.2 |
| REV-14 | Cargos e governança | 8 |
| REV-15 | Ciclo de vida das execuções | 9 |
| REV-16 | V1 em núcleo e conciliação; adiamentos | 10 |
| REV-17 | Critérios de aceite ampliados | 11 |

### 13.3. Limites e status

Esta versão substitui a v0.1 como proposta para discussão do acordo. Foram incorporadas as 17 recomendações da revisão, detalhadas alternativas conservadoras e acrescentados cenários de aceite. Decisões novas, inclusive geração de agenda, exclusividade operacional, exclusão excepcional, política de conflito, tratamento de Sales e estorno, continuam sujeitas à aprovação. Os diagramas Mermaid são conceituais; não representam esquema de banco ou interfaces já implementadas. A revisão usa a documentação consultada nesta sessão e não constitui nova auditoria integral do código, execução de testes, validação de esforço ou alteração do repositório.

**Próximo passo:** iniciar D01 e registrar cada decisão aprovada no `ACORDO.md`; só depois produzir as specs definitivas.
