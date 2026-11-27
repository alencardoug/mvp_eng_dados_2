# ADR-0059 — Abrir a leitura de `analytics` a um consumidor por um papel próprio, com login próprio

| Campo | Informação |
|---|---|
| Estado | Aceita |
| Data | 26/11/2026 |
| Decisor | Owner principal, por delegação (18/11/2026): a alternativa recomendada, registrada como delegada |
| Decisão pendente resolvida | D96 ([Pendências](../pendencias.md)), aberta pelo pedido do `nl_sql` de 25/11/2026 |
| Substitui / é substituída por | — (complementa o [ADR-0011](0011-classificacao-e-papeis-de-acesso.md), que fixou cinco papéis, com um sexto) |

## Contexto

Em 25/11/2026 o `nl_sql` pediu pela caixa de correio, com a autorização do Owner registrada na sessão de lá, um
**login de leitura** no armazém e uma janela para exportar as **27 tabelas de `analytics`** da `v2.3.0`
(`2bceb47`), numa transação `REPEATABLE READ READ ONLY` que aborta se a procedência não for `verified`. O pedido
diz "como o do BI". A conferência contra a governança mostrou que o pedido não é igual ao login do BI:

- o login que existe, `consumption_reader`, é membro de `analyst`, e `analyst` lê **só** as views de
  `consumption` e, em `governance`, a `warehouse_provenance`
  ([Governança §7](../governanca_de_dados.md#7-regras-de-acesso-por-camada));
- a Governança §7 proíbe o que se pede: "Nenhum consumidor de análise recebe acesso direto a `raw`, `raw_legacy`,
  `staging`, `trusted` ou `analytics`. O contrato de consumo é a view";
- o código prevê **um** leitor só (`WAREHOUSE_READER_USER` e `WAREHOUSE_READER_PASSWORD`, `governance.py`);
- `analytics` tem, no pacote da `v2.3.0`, 525 colunas: 9 `personal` (5 em `dim_customer`, 4 em `dim_support_agent`),
  37 `confidential`, 387 `internal` e 92 `public`. Hoje 26 tabelas concedem `select` só ao `transformer`, e a
  `dim_sku_location` também ao `streamer` ([ADR-0057](0057-ponto-de-reposicao-pela-demanda.md)).

O `nl_sql` é uma bancada privada de NL→SQL sobre o modelo dimensional. As 16 views não bastam a ele: a pergunta
em linguagem natural é traduzida contra as fatos e dimensões, e os dados que ele usa até aqui (de 11/11/2026) já
eram as tabelas de `analytics`, lidas do BigQuery com a credencial do Owner. O Owner decidiu lá, em 25/11/2026,
reimportar dado, estrutura e descrições na `v2.3.0` (itens 8 a 10 das Pendências do `nl_sql`).

Um segundo problema decorre do primeiro. O exportador do `nl_sql` exige que a procedência aponte o commit
`2bceb47`. Mas a concessão nova é código posterior à tag: um `dbt-build` da `v2.3.0` recria as tabelas de
`analytics` só com as concessões que aquele código declara, e o papel novo ficaria sem leitura. Conceder à mão
quebra a regra inviolável 3 (nenhuma camada editada manualmente).

## Alternativas consideradas

| Alternativa | A favor | Contra |
|---|---|---|
| **A. Papel novo `explorer`, sem login, que lê as tabelas de `analytics` e a `warehouse_provenance`, declarado no `+grants` da camada; e um login próprio do `nl_sql`, membro só dele, com as garantias do login do BI** (recomendada) | O menor privilégio que atende: o BI continua só nas views. Uma credencial por consumidor, que se revoga e se atribui sozinha. A concessão nasce de código, como as outras, e o `test_acesso` prova o permitido e o negado. No GCP, vira uma conta de serviço a mais pela tradução que já existe | Um sexto papel, que muda a matriz da Governança §7. O código do leitor deixa de ser único e precisa ser generalizado numa área que levou sete rodadas de revisão no lote 2 da v1.1.0. Exige uma versão nova (a concessão não existe na `v2.3.0`) |
| B. Dar `analytics` ao `analyst` | Nenhum papel novo; o login do BI já existe | Amplia o acesso do BI, que não pediu. Desfaz para todos os consumidores o "contrato é a view", que é a asserção testável da §7 |
| C. O `nl_sql` usa o login do BI, com a alternativa B | Nenhum código no leitor | Os dois consumidores na mesma credencial: sem atribuição, e a rotação de um derruba o outro. Herda o contra da B |
| D. A exportação roda daqui, com a credencial do pipeline (superusuário) | Nenhuma concessão nova, nenhuma tag nova; cerca de 1 h | O consumidor passa a ler com o superusuário, o que o login de leitura existe para evitar (Governança §7). O código do `nl_sql` rodaria com o privilégio do pipeline |
| E. O `nl_sql` lê só as views de `consumption`, pelo login do BI | Nada muda aqui | Não atende: as 16 views não são o modelo dimensional que a bancada traduz, e contraria a decisão do Owner no `nl_sql` |

## Decisão

Um sexto papel, `explorer`, sem login, lê todas as tabelas de `analytics` e, em `governance`, só a
`warehouse_provenance`, por concessão declarada no dbt. O nome é uma palavra só, como os outros cinco, porque o
id da conta de serviço do GCP (`mvp-<papel>`) aceita só letras minúsculas, dígitos e hífen. Um login próprio do
`nl_sql`, membro só desse papel, é criado e reposto pelo `garantir()` com as mesmas garantias do login do BI. A exportação se faz na versão que
contém a concessão.

## Consequências

- **Positivas:** o `nl_sql` lê o modelo dimensional sem superusuário e sem alargar o BI. Cada consumidor que se
  conecta tem a própria credencial. A regra da §7 continua testável por asserção de falha, agora com uma
  exceção nomeada: `analyst` continua recusado em `analytics`, `explorer` é recusado em tudo menos
  `analytics` e a `warehouse_provenance`.
- **Negativas:**
  - O "contrato é a view" deixa de valer para todo consumidor. Um consumidor de `analytics` lê o modelo, e não um
    contrato estável: renomear ou remover uma coluna de `analytics` passa a afetar alguém de fora. Aceito porque o
    pacote de metadados por *tag* já é a forma como esse consumidor lê a estrutura.
  - O papel lê as 9 colunas `personal` de `analytics`. Aceito pelo [ADR-0049](0049-separar-a-classificacao-da-exposicao.md):
    o dado é sintético, a exposição é decidida por concessão, e o `nl_sql` é privado e local.
  - O código do leitor passa de um login a uma lista declarada. É a área mais sensível do acesso, e a mudança passa
    por revisão de outro agente antes de ir à janela.
  - A exportação não pode ser na `v2.3.0`: sai uma `v2.3.1`, com o mesmo modelo e o mesmo dado e a concessão nova.
    O `nl_sql` troca o commit que exige, e o pacote dela muda nos `grants_select` de `analytics`.
- **Paridade com o GCP:** a tradução do `+grants` (`dbt/macros/grants_no_bigquery.sql`) dá
  `roles/bigquery.dataViewer` por relação à conta de serviço `mvp-explorer`, criada no `terraform/iam.tf`
  como as outras, uma por papel de `governance.PAPEIS`. A autenticação é por federação de identidade, sem chave
  guardada. As 9 colunas `personal` têm *policy tag* ([ADR-0025](0025-policy-tags-por-fluxo-automatizado.md)), e
  a conta não recebe `fineGrainedReader`: no GCP elas ficam negadas ao papel. Essa diferença em relação à fase local,
  que não tem segurança por coluna, é aceita.
- **Documentos a atualizar** (com a implementação):
  - [Governança de Dados](../governanca_de_dados.md) §7: a linha do papel, a exceção à regra das camadas e o
    segundo login;
  - [Consumidores](../consumidores.md) §1 e §3: o `nl_sql` lê pelo próprio login; §5 e §6: a `v2.3.1`;
  - [Execução Local](../execucao_local.md): as variáveis do segundo login no `.env`;
  - [`.env.example`](../../.env.example): as variáveis, sem valor;
  - [README](../../README.md), *Decisões já tomadas*: seis papéis.

## Retificação de 27/11/2026

O texto acima é o aceito em 26/11/2026 e não foi alterado. A revisão da implementação por outro agente (rodada 1,
RVLN-1-01) mostrou que o parágrafo **Paridade com o GCP** afirma o contrário do que o Terraform declara, e que duas
frases dizem mais do que foi medido. Decidido por delegação do Owner (18/11/2026), na alternativa recomendada:

- **As colunas marcadas, nas duas fases.** Desde a [D79](../pendencias.md#d79--as-policy-tags-quais-níveis-quem-cria-quem-lê-quando-o-fluxo-roda-decidida-em-07112026),
  todo papel de `governance.PAPEIS` recebe `roles/datacatalog.categoryFineGrainedReader` nas *tags* `personal` e
  `confidential` (`terraform/politicas.tf`, `leitores_marcados`, derivado de `local.roles`), e a negação se prova com
  a conta `mvp-prova-sem-leitura`, sem concessão. O `explorer`, por estar em `local.roles`, recebe as duas. Fica
  assim: o papel lê as 9 colunas `personal` **e as 37 `confidential`** de `analytics` também no GCP, como os outros
  cinco e como na fase local. A alternativa — tirar o `explorer` de `leitores_marcados` para cumprir o texto — criava
  uma assimetria entre as fases que a D79 não tem e negava no GCP 46 colunas a um consumidor que exporta as tabelas
  inteiras. Não há diferença entre as fases a aceitar; a frase "no GCP elas ficam negadas ao papel" está errada.
  `tests/test_papeis.py` prende a derivação: todo papel lê coluna marcada.
- **A procedência no GCP.** A view `warehouse_provenance` e o IAM dela não existem no BigQuery (Pendências V3, item
  10): a leitura dela pelo `explorer`, como pelo `analyst`, não tem par na nuvem ainda. É o limite anterior, não um
  novo; a paridade desta decisão é declarada, não medida — a fase GCP está encerrada (Q14).
- **"O mesmo dado".** O que se sabe é que não há mudança de transformação entre a `v2.3.0` e a `v2.3.1`: nenhum `.sql`
  de modelo, *snapshot* ou *seed* mudou, e as 27 relações do pacote só diferem em `grants_select`. A igualdade do
  dado exportado com o da `v2.3.0` **não foi medida**; é a intenção da janela, não um resultado.
