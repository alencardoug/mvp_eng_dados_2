# Achados do nl_sql

> **O que vive aqui:** os achados sobre este projeto, numerados F1, F2, …, com o desvio de cada um. Os
> primeiros vieram do **banco de provas NL→SQL** (projeto apartado `nl_sql`), que deu nome a este
> documento. Depois vieram os outros consumidores (`bi-como-codigo` e `gdados`, Consumidores §4) e as
> revisões deste projeto: os F17 a F30, o F35 e o F36 foram achados aqui. O nome do arquivo fica, porque
> os links o citam. Primeiro as **falhas** deste projeto que o teste revelou; depois as
> **melhorias** de governança que o `nl_sql` construiu; por fim o **registro** cronológico.
>
> **O que não vive aqui:** o desenho do teste, as perguntas, o gabarito e os resultados das
> ferramentas (ver o repositório `nl_sql`, privado: `github.com/alencardoug/nl_sql`, em especial
> `README.md`, `PLANO.md` e `governanca/DESENHO.md`). Este documento **não altera nada**: cada item
> diz onde mexer aqui, mas a decisão e a implementação são do Owner, com ADR quando a mudança pedir.

| Campo | Informação |
|---|---|
| Origem do clone | Dados, `esquema.json` e gabarito do BigQuery `mvp-ed1-gcp` (`analytics`, views `consumption`), em 11/11/2026; dbt de `analytics`, glossário de negócio e modelo de dados deste repositório no commit `cbc5271`, em 12/11/2026 |
| Relação | O `nl_sql` é **dono da própria governança** e não recebe as mudanças daqui. Este documento é a via de volta: o que vale a pena trazer para cá |
| Como manter | Cada melhoria ou falha nova no `nl_sql` ganha uma entrada aqui, no mesmo dia, com o commit do `nl_sql` que a contém |
| Última atualização | 30/11/2026 (o `nl_sql` exporta as 27 tabelas na janela da `v2.3.1`); 30/11/2026 (o `nl_sql` registra o aviso de 27/11: login de leitura na `v2.3.1`, que passa a ser o marco de lá); 25/11/2026 (melhoria do `nl_sql`: reprodução amarrada aos insumos efetivos); 25/11/2026 (melhoria do `nl_sql`: métricas em dois eixos na conferência da exportação); 25/11/2026 (melhoria do `nl_sql`: conferência da exportação antes de promover); 25/11/2026 (melhoria do `nl_sql`: glossário de consumo só com termos de negócio); 25/11/2026 (F37, do `nl_sql`: sete × quatro dimensões SCD tipo 2 nos documentos); 25/11/2026 (o `nl_sql` registra os avisos da `v2.2.0` e da `v2.3.0` e as decisões do Owner de 20/11 trazidas pelo `gdados`); 19/11/2026 (F36 feito, com o antes → depois medido); 18/11/2026 (F36 decidido: D94, ADR-0057); 18/11/2026 (F36, do antes → depois do ciclo; o cabeçalho passa a dizer que os achados vêm também dos outros consumidores e deste projeto); 18/11/2026 (F35, achado deste projeto no Bloco 3 do [plano da reabertura](../PLANO_reabertura_da_base.md)); 17/11/2026 (F31 a F34, dos consumidores na `v2.1.0`, com destino no [plano da reabertura](../PLANO_reabertura_da_base.md)); 17/11/2026 (o `nl_sql` registra o aviso da `v2.1.0`: a reimportação fica para decisão do Owner; o ciclo do Bloco 5R: F22 e F24 a F27 conferidos no armazém); 16/11/2026 (F30, da validade da reserva no legado; F29, da cobertura da autorização pendente; as correções do F22 e do F24 a F27 no ramo do Bloco 5R); 15/11/2026 (F28, da aditividade declarada; F27, da revisão do Bloco 5R; F24 a F26, os significados do Bloco 5 medidos contra o dado; F22 e F23, achados ao desenhar o Bloco 5); 14/11/2026 (`nl_sql@ce09526`; F17 a F20 da auditoria das views daqui) |

---

## 1. Falhas deste projeto reveladas pelo teste

Cada item traz a evidência, o efeito, o que o `nl_sql` fez e **como replicar aqui**. Os achados
F1 a F4 vieram da revisão independente do Codex (`nl_sql/revisao_codex/REVISAO.md`); F5 a F16, da
construção da governança no `nl_sql`.

### F1 — `support_tickets_per_hundred_orders` perde parte do denominador · **Gravidade: alta**

- **Evidência:** `dbt/models/consumption/support_tickets_per_hundred_orders.sql:119–122`. A view
  parte dos chamados (`from chamados_por_mes t`) e recebe os pedidos por `sales_channel_key`
  (`left join pedidos_por_mes p`). A chave do canal é separada por origem. Quando uma origem não tem
  chamado numa categoria naquele mês, os pedidos dela não entram no denominador.
- **Efeito:** ao agrupar por **nome** do canal, 73 de 117 taxas ficam erradas. Exemplo: jan/2024,
  Conta, Aplicativo: o `retail` tem 22 pedidos realizados e 1 chamado, o `legacy` tem 1 pedido e
  nenhum chamado. A view dá 100/22 = **4,55**; o certo é 100/23 = **4,35**.
- **No `nl_sql`:** gabarito corrigido na v2. A métrica `chamados_por_100_pedidos` agrega chamados e
  pedidos **separadamente** no grão final (mês × canal pelo nome) e só então divide.
- **Replicar aqui:** reescrever a view para agregar numerador e denominador cada um no seu grão, e
  só então juntar, sem partir dos chamados. Regerar e conferir contra
  `nl_sql/governanca/canonico/metricas.yaml` (`chamados_por_100_pedidos`).
- **Desvio:** nenhum; a correção é a mesma.
- **Replicado aqui em `9aeea8d`** (14/11/2026): cada lado agregado no seu grão antes de dividir. Os
  chamados por mês × canal pelo nome × categoria; os pedidos por mês × canal pelo nome, somando as
  origens, repetidos em cada categoria. Jan/2024, Conta, Aplicativo: 4,5455 → 4,3478. Teste de unidade e reconciliação com as fatos.

### F2 — `inventory_turnover_by_sku_and_warehouse` mede outra grandeza · **Gravidade: alta**

- **Evidência:** `dbt/models/consumption/inventory_turnover_by_sku_and_warehouse.sql:12` anuncia
  "custo do que saiu ÷ valor médio em estoque". As linhas 56–58 usam
  `inventory_balances.quantity_on_hand × avg(unit_cost)`: o **saldo corrente**, sem recorte
  trimestral.
- **Efeito:** o giro do trimestre usa o saldo de hoje, então compras posteriores mudam o
  denominador de trimestres passados. A view também depende de `inventory_balances` e
  `inventory_movements`, que estão fora das 25 tabelas de `analytics`. Reconstruir o saldo pelos
  movimentos (`sum(quantity_delta)`) diverge em 12 de 5.669 linhas.
- **No `nl_sql`:** a pergunta P11 saiu do teste, que ficou com 19 perguntas.
- **Replicar aqui:** calcular o estoque **médio do período** (saldo inicial + movimentos, ou média
  de *snapshots*), ou renomear a métrica para o que ela é ("CMV do trimestre ÷ saldo corrente
  valorizado"). Exige decisão sobre a regra de valorização.
- **Desvio:** o `nl_sql` não corrige, apenas exclui.
- **Replicado aqui em `69ea446` e `9d50cca`** (14/11/2026), pelo ADR-0052: o estoque médio do trimestre
  (média diária da posição de fim de dia, a custo médio móvel, sem nada posterior), lido do livro em
  `analytics`. As colunas viraram `avg_quantity_on_hand` e `avg_inventory_value_amount`. O giro fica
  indefinido quando a posição de fim de dia é zero em todo o trimestre: dos 1.216 casos, 1.212 têm uma
  correção-relâmpago do gerador no trimestre (V4 das Pendências). A correção sozinha não anula o giro:
  114 trimestres com ela têm valor médio positivo.

### F3 — `dim_customer` e `fact_sales_order_item` discordam sobre a população · **Gravidade: média**

- **Evidência:** 15 clientes, todos `legacy`, têm 38 pedidos na dimensão contra 23 pedidos distintos
  na fato. Em 7 deles, a primeira compra também difere. Exemplo: o cliente `legacy` 21 tem a primeira
  compra em 10/03/2025 na dimensão e em 01/01/2026 UTC na fato. O cliente `legacy` 43 tem uma compra
  na dimensão e nenhuma na fato. As consultas estão em
  `nl_sql/revisao_codex/diagnosticos/P04_primeira_compra.sql`.
- **Efeito:** `first_order_at` e `is_repeat_buyer` da dimensão não reconciliam com a fato. A view
  `new_and_repeat_customers_by_month` usa a fato, e a dimensão documenta os mesmos conceitos.
- **No `nl_sql`:** a P04 aceita as duas leituras. A governança aponta para os campos da dimensão.
- **Replicar aqui:** achar a causa (quarentena, itens ausentes ou alguma transformação anterior) e
  reconciliar, ou documentar o recorte de cada fonte. Vale um teste de reconciliação dimensão × fato.
- **Desvio:** o `nl_sql` não reconcilia; ele aceita as duas leituras.
- **Diagnosticado aqui em `d212c07`** (14/11/2026): a causa é a regra do pai que sobrevive (D35). Os 15
  pedidos a mais da dimensão estão sem item aceito, com todos os itens na quarentena. A regra fica
  (Q7, decidida em 14/11/2026), com teste de reconciliação e a exceção declarada nas descrições.

### F4 — Descrições de coluna erradas ou cortadas · **Gravidade: média**

| Coluna | Problema | Onde |
|---|---|---|
| `dim_carrier.service_level` | A descrição herdada é a definição de **prazo prometido**, e não a da modalidade (`standard`, `express`, `same_day`) | `dbt/models/analytics/_analytics__models.yml:1681` (herdada) |
| `fact_cart_event.event_type` | Lista `open`, mas o dado tem `created` | `_analytics__models.yml:793` e `staging/_retail__sources.yml:565` |
| 4 colunas | Texto cortado com "[…] texto completo no catálogo (dbt docs)", porque o BigQuery aceita no máximo **1.024 caracteres** por descrição de coluna | `dbt/macros/descricao_no_bigquery.sql:20` |
| `fact_support_ticket_event` (tabela) | Manda contar `count(distinct support_ticket_id)`, sem a origem, o que contradiz a regra de identidade `(source_system, id)` | `_analytics__models.yml:2685` |

- **Efeito:** uma ferramenta NL→SQL que só lê o catálogo do BigQuery recebe uma definição errada, ou
  só metade dela.
- **No `nl_sql`:** correção na governança C1 (em andamento). O renderizador do BigQuery vai respeitar
  o limite de 1.024 caracteres **por construção**: texto curto e completo, em vez de longo e cortado.
- **Replicar aqui:**
  - corrigir as três descrições;
  - para as cortadas, reescrever uma versão curta (≤ 1.024) que se sustente sozinha, em vez de
    cortar o texto longo.
- **Replicado aqui em `4e163c9`** (14/11/2026): as três descrições corrigidas e, para as longas, a versão curta que o BigQuery recebe — o texto antes do marcador `<!-- bigquery: fim do texto curto -->` no glossário. `tests/test_descricao_no_bigquery.py` prova, sobre o *manifest*, que nenhuma coluna é cortada.

### F5 — O glossário de receita líquida omite que só conta pedido realizado · **Gravidade: alta**

- **Evidência:** `docs/glossario_de_negocio/receita_liquida.md` define o cálculo sem mencionar
  `is_realised`. Todas as views de receita filtram `where f.is_realised`.
- **Efeito:** quem lê só o glossário, pessoa ou ferramenta, soma pedidos pendentes e cancelados. Foi
  o erro mais frequente do Gemini, em 4 de 19 perguntas (P01, P05, P06 e N1).
- **No `nl_sql`:** a métrica `receita_liquida` e o filtro `pedido_realizado` explicitam a regra e
  valem para todas as métricas de venda.
- **Replicar aqui:** acrescentar a regra ao glossário (receita líquida, ticket médio, lucro bruto) e à
  descrição de `net_revenue_amount`.
- **Replicado aqui em `d3a9f9b`** (a regra no glossário, passo 1 do Bloco 1b) e conferido na versão curta em `4e163c9`.

### F6 — Sete FKs sem teste `relationships` no dbt · **Gravidade: média**

- **Evidência:** a verificação das métricas no `nl_sql` não achou caminho de `fact_sales_order_item`
  para `dim_brand`.

| FK sem teste | Conferida nos dados |
|---|---|
| `fact_sales_order_item.brand_key` → `dim_brand` | 0 órfãos em 7.738 |
| `fact_refund.customer_key` → `dim_customer` | 0 em 120 |
| `fact_refund.payment_method_key` → `dim_payment_method` | 0 em 120 |
| `fact_refund.sales_channel_key` → `dim_sales_channel` | 0 em 120 |
| `fact_payment_transaction.sales_channel_key` → `dim_sales_channel` | 0 em 7.426 |
| `fact_purchase_order_item.date_key` → `dim_date` | 0 em 1.630 |
| `fact_purchase_order_item.category_key` → `dim_category` | 0 em 1.630 |

- **No `nl_sql`:** estão em `governanca/canonico/relacionamentos.yaml`. O total vai de 44 para 51
  FKs, todas conferidas.
- **Replicar aqui:** acrescentar os 7 testes `relationships` em `_analytics__models.yml`.

### F7 — Colunas categóricas sem lista de valores nem significado · **Gravidade: média**

- **Evidência:** só 14 colunas têm `accepted_values`, e nenhuma lista diz o que cada valor significa.
  O `nl_sql` levantou 42 domínios, cobrindo 80 colunas, que precisam de significado: estados do
  pedido, da remessa, do chamado e do reembolso, tipos de transação, códigos do adquirente, tipos de
  movimento, membros "desconhecido" etc.
- **Efeito:** a ferramenta não sabe, por exemplo, que `returned` ainda é venda realizada, ou que
  `51` é saldo insuficiente.
- **No `nl_sql`:** `governanca/canonico/valores.yaml` tem os 42 domínios e 235 valores com
  significado em português e inglês, conferidos contra os dados, sem lacuna.
- **Replicar aqui:** `accepted_values` nas colunas que faltam, mais o significado num bloco
  `{% docs %}` ou em `meta`. Decidir o formato; mudar `meta` pode pedir ADR.

### F8 — Grão declarado em só 10 das 25 tabelas · **Gravidade: baixa**

- **Evidência:** as 10 fatos têm "**Grão:**" na descrição; as 15 dimensões não.
- **Replicar aqui:** declarar o grão de cada dimensão ("uma linha por versão do cliente", "uma linha
  por SKU-variante e versão"…).
- **Também:** `dim_brand`, `dim_category` e `dim_payment_method` não têm descrição de tabela nenhuma
  (`descricao_c0` vazia).
- **No `nl_sql`:** feito em `governanca/canonico/tabelas.yaml` (`nl_sql@f3b96fb`): grão das 25 tabelas, com a
  chave de negócio do grão conferida **única e sem nulo** nos dados (ex.: `dim_customer` =
  `(source_system, customer_natural_key, valid_from)`; `fact_cart_event` = `(source_system, cart_id, event_type)`),
  mais descrição, quando usar, quando não usar (com a tabela certa), versões e membros desconhecidos.
- **Replicado aqui em `b326c66`** (14/11/2026): o grão das 15 dimensões, com a chave de grão conferida única no armazém, e a descrição das três que não tinham.

### F9 — Regras de negócio que só existem dentro das views · **Gravidade: alta**

- **Evidência:** a verificação `nl_sql/governanca/verificar_metricas.py` mostrou que, para reproduzir
  o gabarito só com governança, foi preciso explicitar regras que este projeto só codifica no SQL de
  `consumption`:
  - conversão de carrinho = convertidos ÷ carrinhos **fechados**, pela data de **criação** do
    carrinho;
  - entrega no prazo por **remessa** (e não por item), pela data de **entrega**;
  - tempo do pedido até a entrega por **pedido**, na remessa que fecha o ciclo;
  - CMV em `fact_inventory_movement` (`is_sale`), pela data de **expedição**; a categoria vem do
    produto, porque o movimento não tem `category_key`;
  - reembolso ÷ capturado do **mês inteiro**, e não da transação reembolsada;
  - aprovação = autorizações aprovadas ÷ **tentativas de autorização**;
  - resgates de cupom **sem** filtro de pedido realizado;
  - clientes cadastrados = versão vigente e não excluídos.
- **No `nl_sql`:** `governanca/canonico/metricas.yaml` (30 métricas) e `filtros.yaml` (11 filtros).
  A verificação deu **23 de 23 gabaritos reproduzidos** só a partir dessas definições.
- **Replicar aqui:** trazer essas definições para o glossário de negócio, em forma estruturada
  (fórmula, numerador, denominador, filtro, data, grão). Uma camada semântica (dbt *metrics*) seria
  componente novo e pediria ADR.

### F10 — PK/FK existem só como teste, não como *constraint* · **Gravidade: média**

- **Evidência:** as chaves estão em testes `unique` e `relationships`, mas não chegam ao BigQuery
  como `PRIMARY KEY` / `FOREIGN KEY NOT ENFORCED`.
- **Efeito:** o Gemini (*data insights*), o Knowledge Catalog e o Genie no Databricks usam as
  *constraints* declaradas para descobrir as junções. Testes não chegam a eles.
- **No `nl_sql`:** o Terraform declara as 25 PKs e as 51 FKs a partir do nível C1, depois de
  `checar_chaves.py` provar nos dados que são verdadeiras (sem duplicata, sem órfão).
- **Replicar aqui:** *contract* + *constraints* nos modelos de `analytics`. É mudança de modelagem e
  pede ADR.

---

### F11 — A descrição de uma fato cita uma pergunta do teste · **Gravidade: baixa**

- **Evidência:** `dbt/models/analytics/_analytics__models.yml:1069` (`fact_payment_transaction`): "é a
  pergunta P09".
- **Efeito:** a governança aponta para uma pergunta de negócio pelo número; para uma ferramenta NL→SQL é
  ruído (ela não conhece "P09") e, num teste, é vazamento de pergunta para o metadado.
- **No `nl_sql`:** a descrição C1 da tabela não cita pergunta nenhuma; a regra (as recusas ficam na fato,
  para medir aprovação e tentativas) fica no texto, sem o número.
- **Replicar aqui:** trocar a citação pela regra que ela justifica.
- **Replicado aqui em `b326c66`**: a descrição diz a regra, sem o número da pergunta.

### F12 — Nada diz para agrupar pelo nome quando o mesmo membro existe nas duas origens · **Gravidade: média**

- **Evidência (dados de 11/11/2026):** o mesmo canal, categoria, meio de pagamento, transportadora,
  armazém, fornecedor e campanha aparecem nas duas origens com chaves diferentes (ex.: `Loja online`,
  `Pix`, `Panelas`, `CD Recife` têm uma linha `retail` e uma `legacy`). Já o código de SKU e de cliente
  repete-se entre origens para **entidades diferentes** (`SKU-0000029`, `CUS-0000024`).
- **Efeito:** a regra de identidade `(source_system, id)` está documentada, mas não o seu par: para
  recortar pelos atributos conformados, agrupa-se pelo **nome**. Agrupar pela chave parte "Loja online"
  em duas linhas; agrupar SKU pelo código junta dois itens diferentes.
- **No `nl_sql`:** `tabelas.yaml` declara o `rotulo` de agrupamento de cada dimensão conformada, e o
  `verificar.py` confere que o nome de fato se repete entre origens (reprovou `dim_brand`, onde não se
  repete).
- **Replicar aqui:** dizer na descrição de cada dimensão conformada por qual coluna agrupar, ao lado da
  regra de identidade.
- **Replicado aqui em `b326c66`**: cada dimensão conformada diz por qual nome agrupar; `dim_customer` e `dim_product` dizem que o código se repete entre origens para entidades diferentes (74 e 22 códigos, conferidos).

### F13 — `fact_shipment_item.date_key` não é só a data de despacho · **Gravidade: média**

- **Evidência:** `dbt/models/analytics/fact_shipment_item.sql:131` calcula a data com
  `coalesce(r.shipped_at, r.source_created_at)`; a descrição, em
  `dbt/models/analytics/_analytics__models.yml:1761`, diz "Data de **despacho** da remessa". Nos dados, 346 das
  7.556 linhas são de remessas não despachadas (`is_dispatched` falso), e nelas a data é a de criação.
- **Efeito:** "remessas despachadas por mês" pela `date_key` conta também as que ainda não saíram.
- **No `nl_sql`:** `tabelas.yaml` declara o significado de cada uma das 12 colunas-data das fatos e o
  `verificar.py` confere, linha a linha, que cada uma é a data local de São Paulo do instante declarado
  (só esta tem exceção, restrita a `is_dispatched`). A correção da descrição da coluna vai para
  `colunas.yaml`.
- **Replicar aqui:** corrigir a descrição ("despacho; na remessa ainda não despachada, a criação") ou
  separar as duas datas.
- **Replicado aqui em `b326c66`**: a descrição de `date_key` nas duas fatos de remessa diz a exceção da remessa não despachada.

### F14 — Duas descrições de `fact_refund` não dizem o que a coluna guarda · **Gravidade: média**

- **Evidência (`mvp_eng_dados_2@32397cc`):**
  - `dbt/models/analytics/_analytics__models.yml:1318`: `refunded_at` = "Momento em que o reembolso foi
    concluído". Nos dados de 11/11/2026, a coluna está preenchida nos 120 reembolsos, inclusive nos 8 solicitados
    e nos 2 recusados. O `date_key` sai dela (`dbt/models/analytics/fact_refund.sql:40`,
    `coalesce(r.refunded_at, r.source_created_at)`).
  - `_analytics__models.yml:1337`: `originally_captured_amount` = "Valor movimentado nesta operação". Na verdade
    é o `captured_amount` da transação de captura revertida (`fact_refund.sql:32`; 120/120 batem com
    `fact_payment_transaction.captured_amount`, e todas as transações revertidas são `capture`).
- **Efeito:**
  - "reembolsos concluídos por mês" pela data conta também os solicitados e os recusados;
  - a ferramenta não tem como saber que `originally_captured_amount` não é o capturado do período.
- **No `nl_sql`:** `governanca/canonico/colunas.yaml` corrige as duas (`nl_sql@ce09526`). O `verificar.py` passou a
  exigir correção para toda C0 sabidamente errada (F4 e F14).
- **Replicar aqui:**
  - `refunded_at`: "instante registrado do reembolso; preenchido também nos solicitados e recusados" (ou anular
    fora do concluído);
  - `originally_captured_amount`: "valor capturado na transação que este reembolso reverte".
- **Replicado aqui em `b326c66`**: `refunded_at` corrigido na declaração de origem (`models/payments.py`), e `originally_captured_amount` com texto próprio em `fact_refund`.

### F15 — Descrições apontam para o que não existe na camada `analytics` · **Gravidade: baixa**

- **Evidência (`mvp_eng_dados_2@32397cc`, `dbt/models/analytics/_analytics__models.yml`):**
  - `:667`, `:1878`, `:2105`: "o histórico vive em `order_status_history`", uma tabela da origem. Na
    `analytics`, o histórico é `fact_order_status_event`;
  - `:1419`, `:1834`: "transições válidas em Modelo de Dados §4";
  - `:2578`: "as três condições da invariante 12";
  - 76 citações de ADR, e referências a *macro*, *snapshot*, *seed* e Beam;
  - descrições de coluna que trazem o conceito inteiro do glossário, com a view `consumption` que o implementa
    (ex.: `dim_customer.is_repeat_buyer`).
- **Efeito:** quem lê só o catálogo (uma ferramenta NL→SQL, um analista no BigQuery) recebe uma referência que não
  consegue seguir. Ou recebe o caminho da view pronta, em vez da regra.
- **No `nl_sql`:** as colunas afetadas ganharam texto próprio (estão entre as 67 com texto próprio), e o `verificar.py` reprova jargão do MVP no texto
  resolvido de qualquer coluna.
- **Replicar aqui:** trocar a referência pela regra que ela abrevia ("o histórico está em
  `fact_order_status_event`"; "vigência, mínimo e limite").
- **Desvio:** os ADR continuam úteis no catálogo do dbt *docs*, que é para quem mantém o projeto. Tirá-los só da
  descrição que vai ao BigQuery já resolve.
- **Replicado aqui em `b326c66`**: o estado do pedido aponta para `fact_order_status_event`, os estados de remessa e de compra listam os valores, e o cupom diz as três condições. As citações de ADR ficam no catálogo (o desvio declarado acima).

### F16 — "Data de referência do **armazém**" é ambígua · **Gravidade: baixa**

- **Evidência (`mvp_eng_dados_2@32397cc`):** `dbt/models/analytics/_analytics__models.yml:185`, `:190`, `:696`,
  `:701`, `:812`, `:2206`, `:2211`, `:2335` falam em "data de referência do armazém (`as_of_date`, 01/09/2026)",
  no sentido de *data warehouse*. Na mesma camada, `dim_warehouse` é o "Armazém" físico (centro de distribuição).
- **Efeito:** em português, "armazém" lê-se como `dim_warehouse`. Uma ferramenta pode procurar a data num
  armazém.
- **No `nl_sql`:** "data de referência dos dados (01/09/2026)" nas 9 colunas.
- **Replicar aqui:** "data de referência dos dados" (ou "do *data warehouse*").
- **Replicado aqui em `b326c66`**: "data de referência dos dados" em todas as declarações.

### F17 a F20 — o que a auditoria das 16 views daqui achou (Bloco 1b, 14/11/2026)

Estes não vieram do `nl_sql`: são da auditoria das views deste repositório, pelos três critérios da
etapa 2.11 do `bi-como-codigo` (não aditividade, saldo que depende do tempo, população recortada). Cada
view foi comparada com uma referência independente e com a população da camada responsável
(`tests/test_auditoria_das_views.py`, `tests/auditoria/`). O resultado por view está em
`tests/auditoria/resultado.yml`. Entram aqui pela regra de entrada do plano, que os põe no mesmo
inventário.

### F17 — A P14 perdia o pedido cujos itens foram todos rejeitados · **Gravidade: média**

- **Evidência:** 13 pedidos do legado com todas as remessas entregues e nenhum item aceito (os itens
  na quarentena, em cascata) ficavam fora de `order_to_delivery_time_by_region`, que lia a fato de item.
  É o padrão da D66 no grão do pedido.
- **Corrigido aqui em `12677a3`**, por decisão do Owner de 14/11/2026: a view lê `fact_shipment`
  (ADR-0053). Pedidos: 2.761 → 2.774.

### F18 — A P04 perdia a estreia feita num pedido de itens rejeitados · **Gravidade: média**

- **Evidência:** a estreia saía da fato de item. Para o cliente cujo primeiro pedido teve todos os
  itens rejeitados, a view punha a estreia num mês mais tarde (6 clientes) ou não a contava (1), contra
  a `dim_customer` (F3, Q7).
- **Corrigido aqui em `12677a3`**, pela mesma decisão: a estreia e a recompra saem do grão do pedido,
  `fact_order_status_event`. Estreias: 1.388 → 1.389, iguais às da dimensão.

### F19 — Carrinho convertido sem item · **Gravidade: baixa (observação)**

- **Evidência:** a P07 conta os carrinhos com item, como o glossário define. Ficam de fora 145 sem item
  em `trusted.carts`, e 14 deles estão marcados como convertidos: um carrinho vazio que virou pedido.
- **Efeito:** nenhum na view. É incoerência do dado sintético, e fica como observação de realismo.

### F20 — O ranking da P03 se partiria se o produto mudasse de atributo · **Gravidade: baixa (observação)**

- **Evidência:** `top_skus_by_revenue` agrupa o SKU também por nome, categoria e marca da versão do
  produto. Um SKU que mudasse um desses atributos teria duas linhas e dividiria a receita no ranking.
  Hoje, 0 dos 595 SKUs vendidos têm mais de uma combinação.
- **Efeito:** nenhum no dado atual; risco latente, registrado. A referência da auditoria agrupa pela
  origem com a chave natural e marca o atributo como "VÁRIOS" se ele variar: se o F20 acontecer, ela
  diverge da view.

### F21 — O denominador de pedidos perdia o pedido de itens rejeitados · **Gravidade: média**

- **Evidência** (revisão da auditoria, RVB1b-1-01): a P15 contava os pedidos do denominador na fato de
  item, e os 15 pedidos realizados do legado cujos itens foram todos para a quarentena saíam dele (15
  combinações de mês e canal; 4 delas com chamado e linha na view).
- **Corrigido aqui**, pela regra do pai que conta (D66, Q7): o denominador sai do grão do pedido,
  `fact_order_status_event`, e a conferência de população o compara com `trusted.orders`.
- **Recorte declarado, não corrigido:** o `order_count` das views de receita (P01, P02, P05, P06) conta
  o pedido com item aceito, ao lado da receita do mesmo item. A receita do pedido de itens rejeitados
  não é conhecida, e contá-lo com receita zero baixaria o ticket médio da P02. A conferência de
  população da P02 declara a exceção.

### F22 — O código de retorno do adquirente não tem relação com o resultado · **Gravidade: média**

- **Evidência** (medida no armazém local em 15/11/2026, ao desenhar o Bloco 5): o gerador sorteia o
  `gateway_response_code` na lista `00`, `05`, `51`, `57`, `91`, `GW-OK`, `GW-TIMEOUT`
  (`generator/geracao.yml`, `payment_transactions`), sem olhar o resultado. Em
  `fact_payment_transaction`, o `51` — saldo insuficiente, pela convenção do mercado — aparece em 520
  autorizações aprovadas, o `00` em 30 recusadas, e o `GW-TIMEOUT` em 467 capturas bem-sucedidas; a
  distribuição dos resultados é a mesma para todo código, dentro da variação do sorteio.
- **Efeito:** uma ferramenta, ou uma pessoa, que leia o código pelo significado convencional explica a
  recusa errado. Foi o que o `nl_sql` declarou no F7 ("`51` é saldo insuficiente").
- **Aqui**, pela decisão do Owner (Q17 do plano da base dos consumidores): o domínio do código diz que
  ele não tem significado de negócio neste dado e que o resultado está em `transaction_result`; nenhum
  número muda. **Revisto em 15/11/2026** (Q26): a correção do gerador entra na regeneração do Bloco 5R, no
  fim da fase; o código passa a seguir o resultado, e o significado de cada código vira proposta para o
  aceite do Owner. Até o ciclo, o domínio declara o que a Q17 decidiu. **No ramo `bloco-5r` (16/11/2026):** o mapa aceito
  (Q41) está em `generator/geracao.yml` — `succeeded` → `00`, `pending` → `GW-OK`, `failed` → um dos cinco
  motivos de recusa, por peso —, guardado pela invariante 19 do Modelo de Dados §4. No varejo, as 7.102
  transações seguem o mapa: 3.381 autorizações e todas as capturas, estornos e reembolsos com `00`, 74
  pendentes com `GW-OK`, 212 recusadas entre `51`, `05`, `57`, `91` e `GW-TIMEOUT`. Medido em memória no gerador corrigido e, depois do ciclo do Bloco 5R (17/11/2026), no armazém, nas duas origens: a guarda `invariante_19_codigo_do_adquirente_segue_o_resultado` passa.

### F23 — As tabelas das Perguntas de Negócio divergem das views · **Gravidade: média**

- **Evidência** (revisão do desenho do Bloco 5, RVB5-2-02, conferida aqui em 15/11/2026): a tabela da P07
  lista `cart_conversion_rate` e `abandoned_cart_value`, e as colunas da view são `cart_conversion_rate_pct`
  e `abandoned_value_amount`; a da P08 aponta `fact_purchase_order_item`, e o CMV da view vem de
  `fact_inventory_movement`; a da P11 ainda tem `quantity_on_hand`, que a ADR-0052 trocou pela média do
  trimestre (`perguntas_de_negocio.md:129`, `:154`, `:195`).
- **Efeito:** o pacote de metadados publica essas tabelas em `questions.*.facts` e `questions.*.measures`;
  um portal, ou uma ferramenta, que procure a medida pelo nome não a acha, ou acha a fato errada.
- **Aqui:** no Bloco 5, a tabela de cada pergunta passa a ser gerada da declaração das métricas
  (`metricas.yml`), com os nomes físicos; o texto da pergunta fica à mão.

### F24 — O estado do cliente e o do produto não têm relação com a venda · **Gravidade: média**

- **Evidência** (medida no armazém local em 15/11/2026, ao medir os significados do Bloco 5 contra o dado):
  dos pedidos realizados, 165 são de cliente `pending` e 150 de cliente `blocked`, na versão da dimensão
  que a fato aponta; dos itens de pedido realizado, 51 são de produto `draft` e 96 de produto
  `discontinued`. Nenhum cliente nem produto tem mais de uma versão, então o estado já era esse na venda.
  As duas origens têm o caso (`retail`: 161 e 143 pedidos, 48 e 77 itens; `legacy`: 4 e 7, 3 e 19). A
  causa: o gerador sorteia o estado por peso (`generator/geracao.yml`, `customers` e `products`) e escolhe
  o cliente e a variante do pedido entre todos (`generator/domains/vendas.py`), sem olhar o estado.
- **Efeito:** o significado aceito pelo Owner (Q19) — `pending` é cadastro não concluído, `blocked` é
  cliente impedido de comprar, `draft` é produto não publicado — é desmentido pelo próprio dado; quem
  filtra a venda pelo estado conclui que a empresa vende a quem não pode comprar.
- **Aqui**, pela decisão do Owner (Q21 e Q23 do plano da base dos consumidores): corrigir o gerador e
  regerar as duas origens, no Bloco 5R — uma regeneração só, no fim da fase (Q25); os números das views
  mudam. **No ramo `bloco-5r` (16/11/2026):** os candidatos de carrinho e de pedido passam a ser escolhidos pelo instante do
  evento, e a variante inativa segue a regra do `discontinued` (Q39); invariante 15. No varejo, nenhum
  pedido nem carrinho identificado de `pending` ou `blocked`, nenhum item de `draft`, e nenhuma venda de
  `inactive`, de `discontinued` ou de variante inativa dentro da janela; os 25 produtos `discontinued`
  continuam com venda antiga, e 193 dos 210 clientes `inactive`, com pedido antigo. Medido em memória no gerador corrigido e, depois do ciclo do Bloco 5R (17/11/2026), no armazém, nas duas origens: a guarda `invariante_15_cadastro_respeitado_no_tempo` passa.

### F25 — A remessa extraviada aparece em pedido entregue · **Gravidade: média**

- **Evidência** (a mesma medida): 13 remessas `lost` estão em pedido `delivered`; em 9 delas o pedido não
  tem nenhuma remessa entregue. Todas são do `retail`. A causa: o laço de `remessas`
  (`generator/domains/logistica.py`) troca por `lost` a remessa sorteada como `delivered` — o contrário do
  que a *docstring* de `_garantir_extravio`, logo abaixo, diz evitar ("não de uma entregue, que seria
  contradição com o estado do pedido"). À parte, uma remessa do `legacy` (`SHP-00000081`) está
  `returned` sem evento de devolução no livro de entrega: os eventos dela terminam em `delivered`. Não é
  defeito do gerador: o catálogo do legado injeta `FK_ORPHAN` no `shipment_id` do evento de devolução
  (`81` → `952899`), e a limpeza o rejeita (revisão do Bloco 5R, RVB5R-1-06).
- **Efeito:** o pedido diz que chegou e nenhuma remessa dele chegou; a pontualidade e o ciclo de entrega
  (P13, P14) contam um pedido cuja entrega não existe.
- **Aqui**, pela decisão do Owner (Q22 e Q24): corrigir o gerador e regerar, no Bloco 5R, no fim da fase
  (Q25). **No ramo `bloco-5r` (16/11/2026):** o extravio sai das remessas em trânsito, com o volume mantido (Q43) — 0,4% de
  todas as despachadas; invariante 16. No varejo, 14 remessas `lost`, todas em pedido `shipped` (antes, 13,
  todas em pedido `delivered`). Medido em memória no gerador corrigido e, depois do ciclo do Bloco 5R (17/11/2026), no armazém, nas duas origens: a guarda `invariante_16_extravio_so_em_transito` passa.

### F26 — O chamado é reaberto sem ter sido resolvido · **Gravidade: baixa**

- **Evidência** (a mesma medida): os 14 chamados com evento `reopened` não têm evento `resolved` antes
  dele, e todos estão `in_progress`; e o chamado `resolved` tem `closed_at` preenchido, como o `closed`
  (`is_closed` verdadeiro nos dois). Todos são do `retail`. A causa: `_eventos`
  (`generator/domains/atendimento.py`) acrescenta o `reopened` ao chamado em andamento sem a resolução
  anterior, e o `closed_at` é preenchido para os dois estados de `_ENCERRADOS`.
- **Efeito:** a reabertura, que pelo significado aceito (Q19) é a de um chamado já resolvido, não tem o
  que reabrir; e o `resolved` não se distingue do `closed` pelo dado, embora o significado diga que ainda
  não foi fechado.
- **Aqui**, pela decisão do Owner (Q22 e Q24): corrigir o gerador e regerar, no Bloco 5R, no fim da fase
  (Q25). **No ramo `bloco-5r` (16/11/2026):** os eventos obrigatórios entram antes dos opcionais, e o `closed_at` fica só no
  `closed`; invariante 17. No varejo, os 15 chamados reabertos têm o `resolved` antes do `reopened`, nenhum
  `resolved` ou `closed` fica sem o evento de resolução, e os 94 `resolved` têm `closed_at` nulo. Medido em memória no gerador corrigido e, depois do ciclo do Bloco 5R (17/11/2026), no armazém, nas duas origens: a guarda `invariante_17_livro_do_chamado_acompanha_o_estado` passa.

### F27 — A reserva de estoque não é de um item do carrinho nem do pedido · **Gravidade: baixa**

- **Evidência** (medida na origem principal, `oltp`, em 15/11/2026, na revisão do Bloco 5R, RVB5R-1-01):
  das 4.200 reservas, só 12 são de um SKU que está no carrinho ou no pedido a que pertencem; 202 são de
  produto `draft` e 323 de `discontinued`. A causa: `_reservas` (`generator/domains/estoque.py`) sorteia o
  par armazém × variante entre todos os que têm movimento e, à parte, o carrinho ou o pedido, sem ligar um
  ao outro.
- **Efeito:** a reserva ocupa saldo de um item que ninguém pediu. A `CHECK origem_unica` garante que ela
  é de um carrinho **ou** de um pedido, não que o SKU seja de um item dele — é uma relação a mais, que não
  é a invariante 8 (a reserva encerrada fora do saldo reservado, Modelo de Dados §4, que vale). O livro de
  estoque não muda: as reservas nascem depois dos movimentos. O efeito está na projeção — o reservado e o
  disponível de `trusted.inventory_balances`, pelas reservas `active` —, e chega à P12, que desconta o
  reservado no filtro de reposição, no `is_stockout` e nos dias de cobertura. A tabela das reservas não
  vira fato em `analytics` (revisão do Bloco 5R, RVB5R-2-01 e 02).
- **Aqui**, pela decisão do Owner (Q28 do plano da base dos consumidores): a reserva passa a ser de um SKU
  do carrinho ou do pedido dela, no Bloco 5R, no fim da fase. **No ramo `bloco-5r` (16/11/2026):** a reserva nasce de um item, com
  o SKU e a quantidade dele (Q40), no máximo uma por item; invariante 18. No varejo, as 4.200 reservas são
  de um item da própria origem; a divisão efetiva entre carrinho e pedido, que não é a declarada (Q45),
  está medida na [Geração de Dados §4.3](geracao_de_dados.md#43-onde-os-números-vivem). Medido em memória no gerador corrigido e, depois do ciclo do Bloco 5R (17/11/2026), no armazém, nas duas origens: a guarda `invariante_18_reserva_e_de_um_item_da_origem` passa.

### F28 — A contagem de pedidos da P06 se diz aditiva e se repete entre categorias · **Gravidade: baixa**

- **Evidência** (medida no armazém local em 15/11/2026, ao declarar a aditividade das métricas do Bloco 5,
  `bloco5_aditividade_order_count_20261115.txt`): a soma de `order_count` em `discount_share_by_channel` dá
  5.826 contra 3.292 pedidos realizados distintos; o pedido com itens de duas categorias raiz conta nas duas.
  A descrição da coluna diz "Aditiva — pedidos realizados distintos […], por canal e mês", mas o grão da view
  tem também a categoria raiz. Na P01 a mesma contagem já se diz "Não aditiva entre categorias"; na P02 e na
  P05, que não agrupam por categoria, a soma dá os 3.292, e "Aditiva" está certo.
- **Efeito:** quem soma a coluna pelas categorias, como a descrição autoriza, conta pedidos a mais.
- **Aqui:** a descrição passa a "Não aditiva entre categorias", como a da P01, e o grão certo; e a aditividade
  de cada coluna das views passa a ser declarada no `metricas.yml` e conferida contra o começo da descrição
  (Bloco 5, Parte B, a tabela gerada das perguntas). Muda o texto, não o valor nem o esquema.

### F29 — A autorização pendente some quando os pedidos em aberto são poucos · **Gravidade: baixa**

- **Evidência** (medida em memória em 16/11/2026, ao conferir a cobertura da invariante 19 no perfil de que
  o legado parte — fator 0,05, semente do catálogo de falhas): o perfil tem 3 pedidos em aberto, e os 3
  pagamentos deles saíam `authorized`; nenhuma transação com resultado `pending`, e já era assim antes do
  Bloco 5R. A causa: `_desfecho` (`generator/domains/pagamentos.py`) sorteia meio a meio entre `pending` e
  `authorized`, sem garantir os dois.
- **Efeito:** um valor de enumeração cuja presença depende da semente, contra a cobertura em qualquer
  fator do ADR-0014; e, com o mapa do F22, o `GW-OK` não apareceria no legado.
- **Aqui**, pela decisão do Owner (Q46 do plano da base dos consumidores): entra na fila do Bloco 5R. No
  ramo `bloco-5r` (16/11/2026), o gerador garante os dois desfechos em qualquer fator e semente — o sorteio
  só cede quando os pedidos em aberto que restam são tantos quantos os desfechos que faltam, e `orders`
  tem piso de oito linhas, com dois pedidos em aberto garantidos (Q54) —, e a invariante 19 exige os três
  resultados em todo perfil. No armazém, depois do ciclo de 17/11/2026, os dois desfechos e a transação `pending` estão
  presentes nas duas origens (varejo 74 e 61, legado 1 e 1). No perfil do legado muda uma linha (uma
  autorização passa de aprovada a pendente); no varejo, nenhuma.

### F30 — A limpeza do legado trata a validade da reserva como fato consumado · **Gravidade: média**

- **Evidência** (16/11/2026, na sequência de testes do ramo do Bloco 5R): `DATE_FUTURE` — data posterior
  ao corte em campo de fato já ocorrido — vale para `stock_reservations.expires_at`, que é prazo: a reserva
  ativa no corte vence até 48 h depois dele. Em memória, o perfil de que o legado parte tem 4 reservas
  vencendo depois do corte com o gerador do ramo, e a limpeza rejeitava 3 delas sem que nenhuma falha
  tivesse sido injetada; com o gerador de antes, nenhuma — acaso da semente, porque o varejo tem 33.
- **Efeito:** reserva íntegra iria para a quarentena por um defeito que não tem, e o saldo reservado do
  legado perderia as reservas mais recentes.
- **Aqui**, pela decisão do Owner (Q48 do plano da base dos consumidores): a coluna entra nas `promessas`
  do catálogo de falhas (`legacy/catalogo.yml`, versão 10), como `carts.expires_at`; os modelos de limpeza
  são regenerados dele. O `make dbt-build` de 16/11/2026 retratou a captura de então sob a versão 10 com o mesmo
  resultado linha a linha; o lote novo (`9ecb9fe1…`) chegou com o ciclo do Bloco 5R, em 17/11/2026, tratado sob a
  versão 10, e a reserva que vence depois do corte não é mais rejeitada.

### F31 a F34 — o que os consumidores acharam na `v2.1.0` (17/11/2026)

Os quatro vieram dos consumidores, cada um pelo seu canal (Consumidores §4), depois da `v2.1.0`. A correção
de cada um está no [plano da reabertura](../PLANO_reabertura_da_base.md), que diz o bloco. Aqui fica só o defeito.

### F31 — Os eventos do exercício de *streaming* chegam às views · **Gravidade: alta**

- **Origem:** `bi-como-codigo`, UQ-16 (`docs/upstream_questions.md`, 17/11/2026).
- **Evidência:** no ciclo de 17/11/2026, o `make stream-produce LIMITE=2200` (diário do Bloco 5R, E4, 02:57 UTC)
  gravou 2.200 eventos no livro da origem, com a data do relógio e depois da `as_of_date` (2026-09-01). A
  sincronização e o `dbt-build` da E9 (03:05) os levaram ao `analytics`. O produtor também move
  `oltp.inventory_balances` (`streaming/producer.py`, `_mover_saldo`). O BI mediu 984 movimentos `sale` sem
  pedido, R$ 6.604.745,09 de custo na P08 de novembro, 17.555 unidades de saída na P11 de 2026-T4 e o saldo
  −7 do SKU-0000030 no CD São Paulo, na P12. A revisão do plano recalculou o custo, as saídas e o saldo sobre as
  capturas do BI, sem medida nova no armazém. O vínculo de venda da consulta do BI não é o que o gerador grava (plano,
  Bloco 2, item 4), e os 984 ainda não foram recontados pelo vínculo certo.
- **Efeito:** a P08, a P11 e a P12 da `v2.1.0` respondem com movimentos de um exercício de teste, datados
  depois do corte.
- **Aqui:** a D93 (forma (e) da Q64): o exercício roda antes da regeneração, sobre o estado que ela descarta, e
  uma guarda reprova o estado publicado que o tiver. Plano, Blocos 2 e 5.

### F32 — As relações sem descrição não têm guarda · **Gravidade: média**

- **Origem:** `gdados`, `docs/alinhamento_entre_projetos.md` §7 (17/11/2026).
- **Evidência:** o pacote em `eb11709` lista 123 relações sem descrição (`description_gaps` com `column` nulo):
  40 em `raw_legacy`, 30 em `raw`, 29 em `trusted`, 19 em `staging`, 4 em `snapshots` e 1 em `quarantine`. O
  [Dicionário de Dados](dicionario_de_dados.md) §1.1 diz que objeto sem descrição bloqueia a etapa, mas
  `tests/test_descricao.py` só conta colunas. O "141 → 0" de Consumidores §5 é das colunas.
- **Efeito:** o portal mostra 123 relações em branco, e nada impede a próxima.
- **Aqui:** as descrições no dono declarativo de cada grupo, e a guarda com teto zero. Plano, Bloco 3.

### F33 — A nota do custo do GCP está desatualizada no pacote · **Gravidade: baixa**

- **Origem:** `gdados`, §7 (17/11/2026).
- **Evidência:** a entrada `registro_fase_gcp` de `environments` diz "o custo real entra quando o faturamento
  fechar" (`models/pacote.py:97` e o exemplo do pacote). O custo foi lido em 16/11/2026
  ([Capacidade](capacidade_e_recuperacao.md) §2.14), e `environments` não tem entrada para esse documento.
- **Efeito:** o portal diz que o custo não foi lido.
- **Aqui:** a nota atualizada e a entrada nova. Plano, Bloco 4.

### F34 — O destino das chaves estrangeiras fica fora do pacote · **Gravidade: média**

- **Origem:** `gdados@52c4359`, §7 (17/11/2026).
- **Evidência:** em `eb11709`, os 76 testes `relationships` do pacote trazem a relação e a coluna testadas, mas
  não as referenciadas. As 26 PKs e as 58 FKs de `analytics` ([ADR-0056](adr/0056-chaves-declaradas-em-analytics.md))
  não estão no pacote.
- **Efeito:** a página de estrutura do `gdados` não desenha o diagrama entidade-relacionamento.
- **Aqui:** `relations.*.primary_key` e `relations.*.foreign_keys`, derivados pela mesma regra que instala as
  chaves (`dbt/macros/chaves.sql`), e o destino em cada `relationships`. Campos novos, formato 1. Plano, Bloco 4.

### F35 — A quarentena das entregas não guarda a origem · **Gravidade: média**

- **Origem:** este projeto, na validação do Bloco 3 do [plano da reabertura](../PLANO_reabertura_da_base.md)
  (18/11/2026). Não veio de consumidor; entra aqui porque é o registro dos achados da fase.
- **Evidência:** `quarantine.rejected_shipment_deliveries` lê `trusted.shipments`, que empilha as duas origens,
  e não leva `source_system`. O `shipment_id` se repete entre elas. Na `v2.1.0`, a tabela tem uma linha, a
  remessa 45, que só se sabe ser do legado cruzando com `trusted.shipments` (consulta só leitura, 18/11/2026).
  O teste `entrega_projetada_tem_evento_no_livro` já contornava isso lendo `trusted.shipments` "porque ela não
  guarda a origem" (Q62 do [plano da base dos consumidores](../PLANO_base_dos_consumidores.md)).
- **Efeito:** quem audita a quarentena não sabe de que origem é a remessa rejeitada, e a linha do legado e a do
  varejo com o mesmo `shipment_id` seriam indistinguíveis.
- **Aqui:** a coluna `source_system` na relação, com unicidade em `(source_system, shipment_id)`, como as
  outras relações de duas origens ([ADR-0039](adr/0039-alcance-da-procedencia.md): `source_system` em toda tabela que recebe registros de mais de um sistema). Mudança de esquema, anunciada em
  Consumidores §5. Plano, Bloco 3.

### F36 — O ponto de reposição fixo deixa de distinguir com o estoque da V5 · **Gravidade: média**

- **Origem:** este projeto, no antes → depois do ciclo da reabertura (linha H2 do diário, 18/11/2026).
- **Evidência:** a P12 (`skus_below_reorder_point`) compara o disponível com um ponto de reposição fixo, 25
  unidades (`reorder_point_units`, igual para todo par). A V5 dimensionou a compra e a abertura pela venda de
  60 dias, e a venda é esparsa (cerca de 0,4 unidade por par e trimestre; Plano da reabertura, Bloco 2). Depois
  do ciclo, a mediana do disponível na P12 é 1 unidade, e **2.868 dos 3.047 pares (94%)** estão abaixo do ponto (até 18/11/2026 este texto dizia 3.046, que é a projeção de saldo,
  sem o par legado (1, 12); a P12 a lê por *left join*, e o universo dela é o livro),
  410 sem estoque. Na `v2.1.0` eram 571 linhas, 80 sem estoque. O limiar do alerta de estoque baixo do
  *streaming* é o mesmo, 25 (`streaming/fluxo.yml`).
- **Efeito:** a P12 responde "quase tudo" e deixa de separar o SKU que precisa de reposição do que não precisa.
  O dado é coerente com a regra; a regra é que não acompanhou a V5.
- **Aqui:** o ponto de reposição derivado da demanda de cada par (a demanda no prazo de reposição, mais uma
  margem), declarado no glossário e no `.yml`, com o alerta do *streaming* lendo a mesma regra. Muda uma regra de
  negócio publicada, então pede ADR e uma fase própria, com o antes → depois medido. Não entra nesta fase
  (decidido por delegação do Owner, 18/11/2026).
- **Decidido (D94, 18/11/2026):** a regra está no [ADR-0057](adr/0057-ponto-de-reposicao-pela-demanda.md): o
  ponto pela venda de 365 dias, com prazo de 28 dias e margem de 14, e o *streaming* lendo o ponto do armazém. A
  implementação é a fase do F36. Medido em leitura: ~213 pares abaixo (7%), que, com este dado, são as rupturas
  com venda no ano.
- **Feito (19/11/2026):** o [plano do ponto de reposição](../PLANO_ponto_de_reposicao.md), com o ciclo da
  reabertura (Q77). O ponto mora em `analytics.dim_sku_location` (Q75), a P12 o lê, e o alerta do *streaming* usa o
  do par, lido do armazém no lançamento. **Medido no ciclo:** a P12 publicada passa de **2.868 a 213** linhas, todas
  em ruptura com venda no ano (Consumidores §5), e as outras 15 views não mudam; o ponto é 0 em 1.387 pares, 1 em
  1.637 e 2 em 23. Ao vivo, sobre o estado descartado depois, 2.200 eventos deram 306 travessias, cada uma com um
  alerta no ponto do par (291 de ponto 1, 5 de ponto 2, 10 de ponto 0). Continua o que o ADR-0057 aceitou: com
  este dado, "abaixo do ponto" coincide com "em ruptura".

### F37 — Os documentos dizem sete dimensões SCD tipo 2; a implementação tem quatro · **Gravidade: baixa**

- **Origem:** `nl_sql`, ao derivar a regra das versões do pacote (25/11/2026, fila R4 do `AGENTS.md` de lá).
  Declarado, lido só pelo Git; nada medido no armazém.
- **Evidência (`mvp_eng_dados_2@2bceb47`):** dizem **sete** (cliente, produto, categoria, fornecedor, armazém, cupom,
  agente): `docs/adr/0017-chaves-substitutas-e-scd.md:13` e `:35`, `docs/modelo_de_dados.md:621`, `:644`, `:646`
  e `:840` ("7" snapshots), `docs/materializacao.md:133`. Implementam e dizem **quatro** (`dim_coupon`,
  `dim_customer`, `dim_product`, `dim_support_agent`): `dbt/snapshots/_snapshots.yml:10`, `:154`, `:323` e `:426`
  e os quatro `.sql`; as colunas `valid_from`/`valid_to`/`is_current` no pacote (`docs/pacote_de_metadados.json`,
  `relations`); `docs/pendencias.md:205`, `docs/registro_fase_gcp.md:3005`, `docs/streaming.md:395`. O fornecedor
  já declara a divergência na própria descrição (`dbt/models/analytics/_analytics__models.yml:1405`, tipo 1).
- **Efeito:** quem deriva a lista do ADR ou do modelo aplica vigência a dimensões sem essas colunas, ou declara
  uma política temporal que não existe. Não se viu erro no dado nem nas consultas.
- **O `nl_sql` fez:** tirou a lista das colunas de vigência do pacote (quatro), conferiu com os quatro snapshots e
  verifica a lista contra o pacote (`governanca/verificar.py`); o ADR fica citado só para o mecanismo.
- **Como replicar aqui:** dizer no ADR-0017 e no Modelo de Dados (§3.2 e as linhas 621 e 840) e em `materializacao.md` que
  sete era o inventário inicial e quatro é o implementado; um teste que compare a lista declarada com os modelos
  que têm vigência. Não muda mecanismo nem dimensão.
- **Desvio:** nenhum; o `nl_sql` segue as quatro implementadas.

## 2. Melhorias de governança do `nl_sql` replicáveis aqui

| Melhoria | No `nl_sql` | Equivalente aqui | Desvio |
|---|---|---|---|
| Domínios de valores com significado | `governanca/canonico/valores.yaml` | `accepted_values` + `{% docs %}` | Lá há também a versão em inglês, que aqui não existe (regra de idioma do `CLAUDE.md`) |
| Filtros nomeados | `canonico/filtros.yaml` | Glossário de negócio | — |
| Métricas estruturadas com SQL e verificação contra resultado esperado | `canonico/metricas.yaml` + `verificar_metricas.py` | Glossário estruturado, ou dbt *metrics* (ADR) | Lá a verificação é contra o gabarito do teste; aqui seria contra as views |
| Verificação automática "o dado tem valor fora da lista?" | `governanca/verificar.py` | `accepted_values` já faz parte disso | — |
| Ondas de criação por FK | `governanca/montar.py` | — (o dbt ordena por `ref`) | Só faz sentido com *constraints* declaradas |
| Descrição dentro do limite do BigQuery | renderizador (em construção) | Reescrever as descrições longas em vez de cortar | — |
| Descrição de coluna por precedência (própria > padrão por família > original), com verificação de limite, jargão e correção obrigatória da original errada | `canonico/colunas.yaml` + `verificar.py` | Um `{% docs %}` por família (chave substituta, vigência, exclusão lógica) e um teste que lê o `manifest.json` | — |
| Ficha de tabela verificada nos dados (grão único, significado de cada data, versões, rótulo, membro desconhecido) | `canonico/tabelas.yaml` + `verificar.py` | Descrição de tabela do dbt + testes `unique_combination_of_columns` e um teste de data local por fato | Lá a verificação lê o Parquet congelado; aqui seria teste dbt |
| Regras globais e glossário derivados do pacote por *tag*, cada entrada com fonte `arquivo:linha`, e uma verificação que relê a fonte e reprova erros plantados (fonte ausente, coluna inexistente, número tirado do dado, lista de versões diferente do pacote) | `canonico/regras_globais.yaml`, `canonico/glossario.yaml` + `verificar.py` | Um teste que compare o que os documentos declaram (lista SCD, data de referência) com o `manifest.json` | Lá só as 25 tabelas do comparativo |
| Contexto de NL→SQL só com termos de negócio: o glossário de consumo cita apenas `docs/glossario_de_negocio/`; os termos de engenharia (grão, SCD, chave substituta, procedência, quarentena) ficam nas regras de uso, e a verificação reprova termo com fonte no glossário técnico | `canonico/glossario.yaml` (15 termos) + `verificar.py` | A distinção de público que `docs/glossario.md:3` e `:6` já declaram, levada aos artefatos de consumo (pacote de metadados) | Lá a seleção dos 15 termos é do comparativo; aqui não remover nada do glossário técnico |
| Conferência da exportação antes de promover: o manifesto é relido de forma independente (sha256 dos bytes e contagem por releitura do Parquet, sem importar o exportador), as consultas de referência rodam sobre o corte novo e gravam um resultado **candidato** com relatório de impacto por pergunta (igual, mudou, erro), sem tocar o vigente; erros plantados (arquivo alterado, contagem falsa, tabela repetida) reprovam antes de gerar saída. As métricas declaradas são conferidas em **dois eixos**: contra o resultado vigente (o impacto do corte) e contra o candidato do próprio corte (a governança reproduz a fotografia nova?); dado mudado dá divergência só no vigente, candidato adulterado só no candidato, e divergência é achado, não erro de execução | `importacao/pos_janela.py` + `testar_pos_janela.py` | O que `docs/consumidores.md:59-70` (`mvp_eng_dados_2@2bceb47`) pede da janela, levado até a conferência do lado do consumidor: um roteiro de recebimento para quem importa um corte | Lá as 24 consultas e as 25 tabelas são do comparativo; a conferência não amplia o que `verified` afirma |
| Reprodução de um artefato renderizado amarrada só aos insumos efetivos: o preparo guarda o sha256 do modelo e do desenho, e a leitura de documentação (uma revisão) entra citada por seção e data, sem hash; um erro plantado prova que acrescentar uma linha à revisão não muda os três artefatos, byte a byte | `governanca/render_databricks.py` + `testar_render_databricks.py` | O determinismo e a lista de insumos do pacote (`docs/pacote_de_metadados.md:36` e `:83`, `mvp_eng_dados_2@2bceb47`), levados ao consumidor: o hash cobre o que alimenta a saída, não as notas sobre ela | Não pede tirar nenhum hash do pacote daqui; é só do preparo do renderizador do `nl_sql` |
| Recebimento do corte amarrado à *tag* lida: o exportador só aceita a procedência `verified` cujo `built_from_commit` é o SHA **completo** da *tag* de onde saem estrutura e descrições; não aceita o `built_from_commit` gravado no pacote (é o da geração, anterior à *tag*: `039eba0` na `v2.3.1`). Dois plantados reprovam: o *build* da `v2.3.0` e o do pacote | `importacao/exportar_v230.py` + `testar_exportacao.py` | No roteiro de conferência do consumidor (`docs/consumidores.md:64-76`, `mvp_eng_dados_2@2f4db64`): dizer que o *build* da janela é do *checkout* limpo **da *tag***, não do `main` (um *build* em `70b3a35` seria recusado lá) | O pacote continua com a procedência da geração; não pede mudar isso |

---

## 3. Desvios deliberados (o que o `nl_sql` faz e não deve ser copiado aqui)

- **Só as 25 tabelas base** no teste: as views `consumption` não sobem, porque o teste mede geração
  de SQL e não busca de view pronta.
- **Pergunta P11 retirada** (por F2), e **gabarito v2** com leituras alternativas aceitas (P04, N5,
  P16).
- **Governança em inglês** derivada da portuguesa, para o conjunto de perguntas em inglês. Os dados
  continuam em português.
- **Datas de referência:** o `nl_sql` congelou os dados de 11/11/2026. Mudanças posteriores daqui não
  chegam lá.

---

## 4. Registro

| Data | Commit `nl_sql` | O que mudou | Itens |
|---|---|---|---|
| 11/11/2026 | `3d0f316` | Primeira medição (Gemini no BigQuery Studio, 5/20) e revisão do Codex: gabarito v2 com 19 perguntas | F1, F2, F3, F4 |
| 12/11/2026 | `b575b98` | Desenho da governança por plataforma; importação única deste projeto (`cbc5271`); PK/FK conferidas nos dados | F10 |
| 12/11/2026 | `018265c` | Valores com significado, filtros, métricas verificadas contra o gabarito (23/23), 7 FKs novas | F5, F6, F7, F9 |
| 12/11/2026 | `e3ad98e` | `nl_sql` com ambiente próprio, sem depender deste projeto; origem do clone registrada | — |
| 12/11/2026 | (este documento) | Limite de 1.024 caracteres por descrição como causa das descrições cortadas; grão das dimensões | F4, F8 |
| 13/11/2026 | `f3b96fb` | `tabelas.yaml`: grão, uso e datas das 25 tabelas, conferidos nos dados; canal de volta passa a ser este repositório (D92) | F8, F11, F12, F13 |
| 14/11/2026 | `ce09526` | `colunas.yaml`: texto das 477 colunas com as correções da original; decisões da resposta central (Q14) | F14, F15, F16 |
| 17/11/2026 | `05a425f` | Recebido o aviso da `v2.1.0` (`eb11709`). O `nl_sql` continua com a importação congelada (11/11/2026 + `cbc5271`). Reimportar nesse marco está para decisão do Owner (`PENDENCIAS.md` item 9 do `nl_sql`), e os próximos passos de lá foram replanejados. Visto de lá: o `valores.yaml` do `nl_sql` declara significados que o dado congelado desmente, e o `GW-OK` está como aprovada, não como pendente (F22). Nenhuma das 19 referências lê essas colunas. Nada a fazer aqui | F22, F24 a F30 |
| 25/11/2026 | `50e1607` | Recebidos os avisos `17b`, de 18/11 (`v2.2.0`, `f5a5173`) e de 19/11 (`v2.3.0`, `2bceb47`): o marco de uma reimportação passa a ser a `v2.3.0`, com 27 tabelas em `analytics`; lá, P08 e N2 do `nl_sql` mudam de gabarito (custo e compra pela V5). Recebidas, pelo `gdados`, as decisões do Owner de 20/11: o `nl_sql` lê o pacote daqui por *tag* como fonte única e a ordem comum é Databricks → AWS → Snowflake. Decidido pelo Owner na sessão do `nl_sql`, no mesmo dia: reimportar tudo na `v2.3.0` (27 tabelas exportadas, 25 medidas), com DuckDB local como motor SQL; a janela e o login de leitura foram pedidos no `alinhamento.md` daqui, com autorização do Owner; o Databricks fica para depois do gabarito novo, na Free Edition, sem gasto (`PENDENCIAS.md` itens 9, 10 e 12 do `nl_sql`). O trabalho local do `nl_sql` passou ao Codex (`AGENTS.md` de lá). Nenhum achado novo. Nada a fazer aqui | — |
| 25/11/2026 | `f072bf3` | Fila local do Codex revisada pelo Claude: motor DuckDB provado nos dados congelados (24/24 referências, 23/23 métricas, chaves OK), exportação da janela testada só *offline*, estrutura e descrições da `v2.3.0` em preparo (27 tabelas, 25 no comparativo; nenhuma mudança de família de tipo nas 477 colunas comuns), regras globais e glossário derivados do pacote; o glossário fica só com os 15 termos de negócio (decisão do Owner de 25/11), com a fonte restrita ao glossário de negócio. Nenhum dado da `v2.3.0` lido ainda | F37; melhoria do glossário de consumo |
| 25/11/2026 | `f072bf3` | Lote R7/R8 do Codex revisado pelo Claude: pós-janela num comando (manifesto relido, gabarito candidato e relatório de impacto, sem promover), provado nos dados congelados (24/24, chaves OK, 23/23 métricas); esqueleto do renderizador do Databricks (25 tabelas, 51 FKs, sem textos novos). Correções na fila do Codex (R9). Nenhum dado da `v2.3.0` lido ainda; nenhum achado novo daqui | Melhoria: conferência da exportação |
| 25/11/2026 | `f072bf3` | R9 do Codex revisado pelo Claude: no renderizador do Databricks, o `COMMENT` preserva aspas e barras pela regra da doc; tipos e forma do espaço do Genie conforme a doc; a pós-janela confere as métricas contra o vigente e contra o candidato (`docs/consumidores.md:59-70`, `docs/pacote_de_metadados.md:96`, `mvp_eng_dados_2@2bceb47`). Nenhum dado da `v2.3.0` lido ainda; nenhum achado novo daqui | Melhoria: conferência da exportação (métricas em dois eixos) |
| 25/11/2026 | `f072bf3` | R10 do Codex revisado pelo Claude: o preparo do renderizador do Databricks deixa de guardar o hash da revisão (citada por seção e data), e uma seção nova da revisão não quebra mais a conferência; `--dados` e `--gabarito` relativos resolvem pela raiz. Fim da fila R1–R10. Nenhum dado da `v2.3.0` lido ainda; nenhum achado novo daqui | Melhoria: reprodução amarrada aos insumos efetivos |
| 30/11/2026 | `c626573` | Recebido o aviso de 27/11 (login `nl_sql_reader`, papel `explorer`, ADR-0059; *build* limpo na `v2.3.1`, `2f4db64`). O marco do `nl_sql` passa da `v2.3.0` para a `v2.3.1` em tudo (dados, estrutura, descrições, glossário), para manter a fonte única por *tag*. Medido lá só pelo Git (`2bceb47..2f4db64`): nas 27 relações de `analytics` do pacote muda só `grants_select`; `dbt/` muda só em *grants* e comentários; glossário de negócio e ADR-0017 iguais. A troca (R11 do Codex de lá) foi feita e revisada pelo Claude no mesmo dia: estrutura das 27 tabelas, 9 regras e 15 termos iguais aos da `v2.3.0`, salvo *commit* e linha das fontes; o exportador passa a exigir o SHA completo da *tag*. Janela pedida no `alinhamento.md` daqui. Nenhum dado lido ainda; nenhum achado novo | Melhoria: recebimento do corte amarrado à *tag* lida |
| 30/11/2026 | `c626573` | Janela de leitura aberta por esta sessão, a pedido do `nl_sql` (aprovação do Owner de 27/11). Nenhum pedido do `gdados` nem do BI na caixa de correio; nenhum *build* depois do de 27/11: `governance.warehouse_provenance` diz `verified`, `built_from_commit` = `2f4db647095ccad0e5d849c6d34cc4a116351875` (`v2.3.1`), invocação `bac2880a-c47d-4868-a3de-0ff9b2779d0b`, sem *build* novo. Airbyte pausado. Até o aviso de fim, nada de `dbt-build`, regeneração, restauração nem ingestão aqui | — |
| 30/11/2026 | — (sem commit no `nl_sql` ainda) | Exportação feita na janela, pelo `nl_sql_reader`, numa só transação `REPEATABLE READ READ ONLY` (22:35 UTC): as 27 tabelas de `analytics`, 148.817 linhas, com sha256 por arquivo. Procedência lida na mesma transação igual à da abertura (`verified`, `2f4db64…`, `bac2880a-…`, `sequence` 129). Conferência local do `nl_sql` (`importacao/pos_janela.py`): chaves OK; das 24 referências, 23 mudam de valor com o dado novo e nenhuma dá erro; as 23 métricas reproduzem o gabarito candidato. O gabarito v3 ainda passa por revisão lá. Aviso de fim no `alinhamento.md` daqui; nenhum achado novo | — |
| 30/11/2026 | — | Janela de leitura fechada por esta sessão, com o aviso de fim do `nl_sql` e a autorização do Owner na mesma data. Durante a janela, nada rodou aqui (nem `dbt-build`, nem regeneração, restauração ou ingestão). O projeto volta a poder construir | — |
