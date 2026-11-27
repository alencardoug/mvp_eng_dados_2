# mvp_eng_dados_2 — Engenharia e Governança de Dados de Referência

MVP que constrói, de ponta a ponta, um fluxo de dados sobre um **marketplace de varejo
*omnichannel* sintético**: de um banco transacional PostgreSQL até um **datamart dimensional** com
**governança**, views de consumo e documentação. O projeto é conduzido primeiro em **infraestrutura
local** e, quando maduro, **replicado no Google Cloud Platform** com Terraform, preservando as
mesmas boas práticas.

Todos os dados são **sintéticos**. Nenhum dado pessoal real é usado em nenhuma fase.

**Origem.** Este repositório continua o [`mvp_eng_dados_1`](https://github.com/alencardoug/mvp_eng_dados_1), que ficou **arquivado** no ponto
aprovado `v2.0.0` (13/11/2026): fase local e fase GCP aceitas. Aqui o trabalho segue — completar a
governança de dados —, com liberdade para mudar estruturas ([D92](docs/pendencias.md#d92--o-projeto-continua-no-mvp_eng_dados_2-e-o-mvp_eng_dados_1-fica-travado-decidida-em-13112026)). O histórico de
*commits* e as *tags* `v1.0.0`, `v1.1.0` e `v2.0.0` estão no repositório de origem; os documentos
deste herdam as referências a ele.

```text
Faker → PostgreSQL → Airbyte → dbt → datamart → consumption     (batch, orquestrado por Airflow)
                  ↘ Debezium → Redpanda → Apache Beam ↗        (streaming de estoque)
        legado defeituoso → snapshot → limpeza → quarentena     (segunda origem)
```

## Em resumo

| | |
|---|---|
| **Estado** | Continuação do `mvp_eng_dados_1` desde 13/11/2026 ([D92](docs/pendencias.md#d92--o-projeto-continua-no-mvp_eng_dados_2-e-o-mvp_eng_dados_1-fica-travado-decidida-em-13112026)). Fase local concluída: `v1.0.0`, em 04/10/2026, e a versão de manutenção `v1.1.0`, em 05/11/2026. A fase GCP (Etapa 13, M6) foi autorizada em 06/11/2026, desmontada em 13/11/2026 e **aceita com ressalvas** no mesmo dia, com o custo real lido em 16/11/2026 — o estado é do [Plano](docs/plano_de_desenvolvimento.md), e o processo, do [Registro da fase GCP](docs/registro_fase_gcp.md). Depois dela, a fase da base dos consumidores (13 a 17/11/2026), aceita em 17/11/2026 com a *tag* `v2.1.0` — o [plano dela](PLANO_base_dos_consumidores.md). Depois, a reabertura da base (17 e 18/11/2026), que respondeu ao que os consumidores acharam na `v2.1.0` e fechou com a *tag* `v2.2.0` — o [plano dela](PLANO_reabertura_da_base.md). Depois, a fase do F36, o ponto de reposição derivado da demanda (18 e 19/11/2026, [ADR-0057](docs/adr/0057-ponto-de-reposicao-pela-demanda.md)), que fechou com a *tag* `v2.3.0` — o [plano dela](PLANO_ponto_de_reposicao.md) |
| **Stack** | PostgreSQL · Airbyte (em Kubernetes local) · dbt · Airflow · Debezium sobre Kafka Connect · Redpanda · Apache Beam · Terraform · Docker · Python com SQLAlchemy e Alembic |
| **Escopo** | Na `v2.1.0`: 40 tabelas de origem e uma origem legada defeituosa de propósito; nove camadas no armazém; 11 fatos, 15 dimensões e 16 views de consumo, uma por pergunta de negócio; um pacote de metadados versionado para os portais que leem este repositório |
| **Qualidade** | No fim da fase da base dos consumidores (17/11/2026): `make check` verde com `PASS=1079` e 1.734 testes Python, e o armazém com a procedência `verified`. No aceite da `v1.1.0` (05/11/2026): `PASS=907` e 1.079 testes Python; reconciliação em toda fronteira entre camadas; toda coluna classificada por sensibilidade, conferida por igualdade a cada `make check`. O medido de cada etapa está no [Plano](docs/plano_de_desenvolvimento.md) |
| **Processo** | 33 dias e 306 *commits* do primeiro *commit* à `v1.0.0`; as Etapas 10 a 12 revisadas por um segundo agente, em rodadas até não restar achado |
| **Reprodutível** | O ciclo inteiro refeito num clone novo e medido passo a passo, e um ponto único de recuperação restaurado de ponta a ponta |

## Para estudar o projeto

A [trilha de estudo da fase local](CONVERSAS_COM_CHAT/trilha_de_estudo_fase_local.html) segue um
pedido e um movimento de estoque por todas as camadas e traz laboratórios de cada ferramenta, com as
saídas reais de uma execução em 04/10/2026. É um HTML autocontido: baixe o arquivo e abra no
navegador, porque o GitHub mostra o código-fonte em vez da página. **Não é documento do projeto** e
fica fora do mapa abaixo: em divergência, vale o documento.

As horas de construção e de estudo são somadas pelo [relógio de estudo](CONVERSAS_COM_CHAT/estudo/README.md),
que publica a [auditoria das horas](CONVERSAS_COM_CHAT/estudo/auditoria.md) com os registros de onde
cada minuto veio. Também fica fora do mapa abaixo.

## Fases

1. **Local (pré-GCP)** — duas origens transacionais, geração determinística de dados, ingestão,
   transformação em camadas, datamart dimensional, um fluxo contínuo restrito ao estoque,
   governança e testes. Tudo reproduzível a partir do repositório.
2. **GCP** — replicação do fluxo na nuvem, provisionada por Terraform, com a mesma governança
   materializada em *policy tags*. A contrapartida de cada peça local está no
   [mapa de paridade](docs/arquitetura.md#5-mapa-de-paridade-local--gcp).
3. **Base dos consumidores** — depois do GCP, de volta ao ambiente local: o que os três projetos que leem
   este repositório precisavam dele — governança completa, pacote de metadados, procedência, chaves e o dado
   sintético coerente com os significados declarados. Fechada na `v2.1.0`
   ([plano](PLANO_base_dos_consumidores.md)) e reaberta em 17/11/2026 para o que os consumidores acharam nela,
   com a `v2.2.0` como marco ([plano](PLANO_reabertura_da_base.md)). Depois dela, a fase do ponto de reposição
   (F36), de 18 e 19/11/2026, com a `v2.3.0` como marco ([plano](PLANO_ponto_de_reposicao.md)).

## Mapa da documentação

Cada assunto tem **um único dono documental**. Se a informação está em dois lugares, é defeito.

| Artefato | O que só existe ali | Situação |
|---|---|---|
| [Termo de Abertura](Abertura_de_projeto.md) | Justificativa, objetivo, escopo, entregas, critérios de sucesso, premissas, restrições, papéis e aprovação | **Aprovado** |
| [`CLAUDE.md`](CLAUDE.md) | Idioma, nomenclatura, *commits*, modo de desenvolvimento assistido e definição de pronto | Vigente |
| [Princípios](docs/principios.md) | As dez regras **P1**–**P10** que governam as decisões | Vigente |
| [Plano de Desenvolvimento](docs/plano_de_desenvolvimento.md) | Etapas, marcos, dependências e critérios de conclusão | Vigente — dono do estado de cada etapa e marco |
| [Arquitetura](docs/arquitetura.md) | Topologia, camadas, componentes, paridade local ↔ GCP e organização do repositório | Vigente |
| [Modelo de Dados](docs/modelo_de_dados.md) | As 40 tabelas transacionais, o modelo dimensional, as invariantes e o contrato do evento de estoque | Vigente — inventário e diagrama **gerados** |
| [Geração de Dados](docs/geracao_de_dados.md) | Motor de geração, perfis de volume, parâmetros e realismo | Vigente |
| [Origem Legada](docs/origem_legada.md) | Banco defeituoso, catálogo de falhas, limpeza, quarentena e empilhamento | Vigente |
| [Streaming](docs/streaming.md) | CDC, transporte, processamento por tempo de evento, saldo em tempo real e alerta | Vigente |
| [Qualidade de Dados](docs/qualidade_de_dados.md) | Estratégia de testes e reconciliação por camada | Vigente |
| [Capacidade e Recuperação](docs/capacidade_e_recuperacao.md) | Dimensionamento por cobertura, medição e ponto único de recuperação | Vigente |
| [Registro da fase GCP](docs/registro_fase_gcp.md) | O processo de construção da Etapa 13, em ordem: comandos, saídas, decisões, becos sem saída, custo — o que sobrevive à destruição da infraestrutura | Em andamento — aberto em 06/11/2026 |
| [Governança de Dados](docs/governanca_de_dados.md) | Regras: dados permitidos, classificação, acesso, retenção, segredos e catálogo como código | Vigente |
| [Segredos tratados](docs/segredos_tratados.yml) | Registro: os achados históricos de credencial já tratados, com o tratamento e o motivo (ADR-0048) | Vigente — conferido pelo `make secrets-history` |
| [Dicionário de Dados](docs/dicionario_de_dados.md) | Registro: objetos, campos, classificação aplicada e linhagem | **Gerado** pelo `make catalog` |
| [Glossário de Negócio](docs/glossario_de_negocio/) | Conceitos do varejo e as perguntas de negócio, importados pelo dbt | Vigente |
| [Glossário Técnico](docs/glossario.md) | Termos de engenharia de dados usados no projeto | Vigente |
| [Achados do nl_sql](docs/achados_nl_sql.md) | O que o banco de provas NL→SQL (projeto apartado) descobriu e mudou, para replicar aqui com os desvios: falhas deste projeto, melhorias de governança e registro | Vigente — aberto em 12/11/2026; de F1 a F34, cada achado com o que foi feito dele até a `v2.1.0`; os F31 a F34, abertos, com destino no [plano da reabertura](PLANO_reabertura_da_base.md) |
| [Consumidores](docs/consumidores.md) | Quem lê este repositório (`nl_sql`, `gdados`, `bi-como-codigo`), como lê, como pede o banco, os canais e o que mudou para quem consome | Vigente — aberto em 14/11/2026; o marco a fixar é a `v2.1.0` (§6) |
| [Pacote de Metadados](docs/pacote_de_metadados.md) | O contrato do pacote da D91 que os portais leem: formato, campos, regras, [esquema](docs/pacote_de_metadados.schema.json) e [exemplo](docs/pacote_de_metadados.exemplo.json); e o arquivo irmão das [amostras de registros](docs/amostras_de_registros.json), com o [esquema](docs/amostras_de_registros.schema.json) dele (§6, [ADR-0058](docs/adr/0058-amostras-de-registros-para-o-publico.md)) | Formato 1, gerado pelo `make catalog` desde 14/11/2026; as amostras pelo `make amostras` desde 19/11/2026 |
| [Pendências do Owner](docs/pendencias.md) | O que está parado esperando decisão sua, em ordem de urgência | Decisões: 1 pendente; verificações e trabalho: 4 adiadas, em 20/11/2026. Quais são, no cabeçalho das [Pendências](docs/pendencias.md) |
| [Registro de Decisões](docs/adr/) | ADRs aceitos e decisões ainda pendentes | 59 aceitos, 1 pendente (D43, adiada) |
| [Materialização no dbt](docs/materializacao.md) | Materializações, estratégias de incremental e o critério de robustez que escolhe entre elas | Vigente — base do [ADR-0016](docs/adr/0016-materializacao-por-camada.md) |
| [Registro de Riscos](docs/riscos.md) | Riscos **R1**–**R14** e seus tratamentos | Vigente |
| [Execução Local](docs/execucao_local.md) | Pré-requisitos e comandos de operação | Vigente |
| [Referências](docs/referencias.md) | Fontes externas que sustentam as decisões | Vigente |

## Decisões já tomadas

As escolhas que mais definem o projeto, cada uma num ADR aceito: domínio de varejo *omnichannel* ·
Airbyte, dbt e Airflow desde a fase local · Terraform como infraestrutura como código · geração com
Faker orientada a configuração · streaming de estoque com Debezium sobre Kafka Connect, Redpanda e
Apache Beam · catálogo como código · **nove schemas no armazém**, com `governance` restrito a
controle e auditoria · **SQLAlchemy e Alembic** · quatro níveis de classificação e seis papéis de
acesso (o sexto pelo ADR-0059) · `src/` como pacote Python instalável · prefixo por tipo nos objetos de banco ·
**volume por proporções e fator de escala**, com o alto volume fora do M6 (D68) · views e
tabelas por camada, com incremental como exceção justificada · chaves substitutas por *hash* e
SCD tipo 2 por *snapshot* · Cloud Composer e Airbyte em contêiner na nuvem, em janela curta ·
**`uv` e Python 3.11** · configuração do gerador em YAML, com o piso de cobertura derivado dos
modelos · **entrega medida em dois grãos** — no prazo pela remessa, ciclo pelo pedido — com a data
realizada tirada do livro de eventos, e não da coluna da remessa · **dimensão que nenhuma pergunta
recorta não é construída**, e a recompra pós-atendimento é ancorada no pedido · **nulo obrigatório
após a limpeza é rejeitado**, sem apagar a evidência da conversão · **a captura legada é
reconciliada na fato incremental por `delete+insert`**, com o *streaming* mantendo o filtro por
tempo de evento · **cada captura do legado é certificada por conteúdo, por *stream* e por *job***,
e só captura certificada é elegível · **a exclusão física do legado é detectada no bruto retido**,
entre capturas certificadas, sem marca nas dimensões — a cascata e o `delete+insert` já retiram do
datamart o que dependia do registro · **a fase local é validada por partes**, sem exigir *batch* e
*streaming* simultâneos — a concorrência entre os dois é medida na fase GCP · **o CTE de limpeza do legado é materializado no
PostgreSQL** — o planejador o embutia em cada referência, a 10× o custo · **segredo achado no
histórico é tratado pelo tipo da credencial** — a local se regenera e se registra, sem reescrever
o histórico; a de nuvem se revoga e se reescreve, pela mão do Owner · **classificar não é expor** —
a classificação continua em todo campo, e a exposição do dado sintético é livre, decidida por
concessão · **a memória do legado é guardada num livro retido**, fora do banco, e nenhuma captura
pendente é finalizada sem registro — toda tentativa termina registrada pelo próprio chamador antes
de qualquer *build* · **o CDC da fase GCP chega ao Pub/Sub pelo Debezium Server**, porque o
Datastream não entrega em Pub/Sub · **o giro de estoque é pelo estoque médio do trimestre**, a custo
médio móvel, sem nada posterior ao dia · **a pontualidade lê uma fato no grão da remessa**, que conta
também a remessa cujos itens foram rejeitados · **a procedência do armazém sai do log de execução em
`governance`**, com garantia estreita: só o último *build* integral, limpo e sem nada depois a verifica ·
**domínios de valores e métricas são declarados uma vez**, num catálogo do glossário, e derivados na
coluna, no teste e no texto, com a métrica reproduzida só pela declaração · **as chaves de `analytics` são
declaradas com contrato**: a PK no contrato, as FKs das `relationships` fora da execução dos modelos, e uma
execução de `analytics` de cada vez · **o ponto de reposição é derivado da demanda de cada par**, por uma regra só,
declarada no dbt e lida pela P12 e pelo alerta do *streaming* · **as amostras de registros publicadas mascaram o
campo pessoal** para o público anônimo, num arquivo próprio ao lado do pacote · **um consumidor lê `analytics` por um papel próprio**, com login próprio,
sem alargar o BI, que continua só nas views.

Contexto, alternativas e consequências de cada uma em [`docs/adr/`](docs/adr/).

## Status

**A fase local está concluída: o M5 fechou em 04/10/2026, com a *tag* `v1.0.0`.** A Etapa 13 —
replicação no GCP com Terraform, o M6 — foi autorizada pelo Owner em 06/11/2026, executada numa janela
de sete dias e desmontada em 13/11/2026, quando o Owner a **aceitou com ressalvas**: quatro critérios
ficam parciais; o custo real foi lido no faturamento em 16/11/2026 ([Registro §61](docs/registro_fase_gcp.md#61-o-custo-real-lido-no-faturamento-16112026)). O estado dela é do
[Plano](docs/plano_de_desenvolvimento.md), e o processo, passo a passo, do
[Registro da fase GCP](docs/registro_fase_gcp.md).

O fechamento (Etapa 12) refez o ciclo inteiro num clone novo do repositório, com `.env` novo, sobre
bancos, Airbyte e Airflow instalados do zero, cada cenário no seu subconjunto de ambiente — sem
*batch* e *streaming* juntos ([ADR-0046](docs/adr/0046-validar-a-fase-local-por-partes.md)). Cada
passo tem duração, memória e tamanho medidos
([Capacidade §2.12](docs/capacidade_e_recuperacao.md#212-o-ciclo-do-zero-medido--b5-25092026)), e o
ciclo achou oito desvios, todos corrigidos na origem. O **ponto único de recuperação** — as fontes e a
memória do armazém num pacote com manifesto — foi restaurado sobre o ambiente povoado em 17 minutos,
com o *re-snapshot* do CDC ([Capacidade §3](docs/capacidade_e_recuperacao.md#3-ponto-único-de-recuperação)).
No aceite, depois de quatro rodadas de revisão final por outro agente: `make check` verde com
`PASS=905` e 637 testes Python, e o histórico inteiro sem segredo não tratado.

**A fase da base dos consumidores fechou em 17/11/2026, aceita pelo Owner, com a *tag* `v2.1.0`**
([plano](PLANO_base_dos_consumidores.md)). Ela corrige aqui o que os três projetos que leem este repositório —
o portal `gdados`, o `nl_sql` e a vitrine `bi-como-codigo` — mostraram que faltava: os números de três views e a
auditoria das 16 contra referências independentes; as descrições, o grão e os textos que o BigQuery corta; o
significado de cada valor categórico e as regras das métricas, declarados uma vez e publicados no
[pacote de metadados](docs/pacote_de_metadados.md) que o `gdados` lê; a procedência do armazém, que diz qual
*commit* o construiu ([ADR-0054](docs/adr/0054-procedencia-do-armazem-no-log-de-execucao.md)); as chaves de
`analytics` como *constraints* ([ADR-0056](docs/adr/0056-chaves-declaradas-em-analytics.md)); e o gerador, que
contradizia esses significados em seis pontos, corrigido e aplicado às duas origens numa regeneração com a
memória do armazém mantida ([Capacidade §2.15](docs/capacidade_e_recuperacao.md#215-a-regeneração-do-bloco-5r-medida--17112026)).
O que mudou para quem consome está em [Consumidores §5](docs/consumidores.md#5-o-que-mudou-para-quem-consome),
e o *commit* a fixar, no §6. Não provado: o efeito no BigQuery, que está desmontado.

Os marcos de M0 a M5, os critérios de cada etapa e o que foi medido em cada uma estão no
[Plano de Desenvolvimento](docs/plano_de_desenvolvimento.md); o que está aberto, nas
[Pendências do Owner](docs/pendencias.md). O ponto de partida da operação é a
[Execução Local](docs/execucao_local.md).

**Depois do M5 (04/10/2026).** A validação do material de estudo, que rodou cada laboratório na
máquina, levantou quatro decisões para o Owner, registradas nas Pendências: a contagem dupla no saldo
do alerta do *streaming* (D62), o medidor do *streaming* que encerra antes de o ramo de alerta drenar
(D63), a chave Fernet do Airflow gerada inválida (D64) e itens vendidos antes do lançamento do produto
no dado sintético (D65). Nada no código foi alterado.

**A versão de manutenção `v1.1.0` foi aceita em 05/11/2026, com a *tag* `v1.1.0`**
([Plano](docs/plano_de_desenvolvimento.md#versão-de-manutenção-v110)). O
[plano do `bi-como-codigo`](https://github.com/alencardoug/bi-como-codigo/blob/895b886/PLAN.md#5-part-i--maintenance-release-v110-of-eng_dados)
a executa neste repositório: as views contam por identificador com a origem, o gerador ganhou a
árvore de categorias, a faixa de preço por folha e o lançamento antes da venda (a D65), a P09 lê o
valor capturado (a D67), as colunas do `analytics` e do `consumption` têm todas descrição, e a
memória do legado passou a ser registrada num livro retido
([ADR-0050](docs/adr/0050-guardar-a-memoria-do-legado-num-livro-retido.md)). Em 04/11/2026 a
regeneração aplicou o gerador às duas origens mantendo a memória do armazém, com `make check` verde,
e o ponto de recuperação passou a ser o da v1.1.0
([Capacidade §2.13](docs/capacidade_e_recuperacao.md#213-a-regeneração-da-v110-medida--04112026)).
A versão inteira foi revisada por outro agente em três lotes por risco — 22 rodadas, 96 achados, todos
tratados —, e o `make check` do último código (`7e12874`) deu verde com `PASS=907` e 1.079 testes Python; o que a revisão
não exercitou ficou registrado para depois, na V1 das [Pendências](docs/pendencias.md).
