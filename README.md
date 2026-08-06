# BCB Data Pipeline

Pipeline de dados end-to-end na AWS, ingerindo indicadores econômicos do Banco Central do Brasil (API SGS), com arquitetura em camadas (medallion) e stack 100% cloud.

## Status atual

✅ Projeto completo: ingestão → storage → catalogação → transformação → testes de qualidade

## Arquitetura

```
API do Banco Central (SGS)
        │
        ▼
  Script Python (ingest.py)
        │
        ├── salva localmente em NDJSON
        │
        ▼
   Amazon S3 (raw/)
        │
        ▼
  AWS Glue Crawler
        │
        ▼
  Glue Data Catalog (bcb_pipeline_raw)
        │
        ▼
  Amazon Athena (query engine)
        │
        ▼
  dbt — staging → intermediate → marts
        │
        ▼
  mart_indicadores_economicos (tabela final)
```

## Fontes de dados

Séries do SGS (Sistema Gerenciador de Séries Temporais) do Banco Central:

| Código | Série | Frequência |
|---|---|---|
| 1 | Dólar comercial (venda) | Diária |
| 11 | Taxa Selic | Diária |
| 433 | IPCA | Mensal |

Período: `01/01/2024` até a data de execução.

## Stack técnica

- **Ingestão**: Python (`requests`, `boto3`)
- **Storage (raw)**: Amazon S3
- **Catalogação**: AWS Glue (Crawler + Data Catalog)
- **Query engine**: Amazon Athena
- **Transformação**: dbt (`dbt-athena-community`)
- **Testes de qualidade**: dbt tests (`unique`, `not_null`)
- **IAM**: usuário dedicado ao projeto + role customizada para o Glue Crawler assumir permissões de leitura no S3

## Modelagem dbt

```
models/
├── staging/
│   ├── stg_dolar.sql          -- tipagem e limpeza da série de câmbio
│   ├── stg_selic.sql          -- tipagem e limpeza da série de Selic
│   ├── stg_ipca.sql           -- tipagem e limpeza da série de IPCA
│   ├── sources.yml            -- declaração das tabelas raw do Glue
│   └── schema.yml             -- testes de qualidade (staging)
├── intermediate/
│   └── int_dolar_selic.sql    -- join de séries diárias (mesma granularidade)
└── marts/
    ├── mart_indicadores_economicos.sql   -- produto final, pronto para consumo
    └── schema.yml              -- testes de qualidade (mart)
```

**Grão da tabela final:** diário. IPCA (mensal) é unido via `date_trunc('month', ...)`, replicando o valor do mês em cada dia correspondente — resolve o problema clássico de granularidades diferentes em séries temporais.

## Estrutura do bucket S3

```
s3://giovanni-pipe-data-proj/
├── raw/
│   ├── dolar_comercial_venda/
│   ├── taxa_selic_diaria/
│   └── ipca_mensal/
├── athena-results/
└── dbt-data/
    └── (tabelas materializadas pelo dbt)
```

## Decisões técnicas e por quê

**Por que NDJSON e não JSON array formatado?**
O Athena (via Hive SerDe) espera um objeto JSON por linha. Um array JSON com indentação quebra a leitura, gerando `HIVE_CURSOR_ERROR`. Ajustado para uma linha por registro.

**Por que filtro de data e não o endpoint `/ultimos/{n}`?**
O endpoint `ultimos` do SGS tem limite de 20 registros por chamada — insuficiente para o volume desejado. O filtro de data não tem esse limite.

**Por que IAM role manual para o Glue Crawler?**
A criação automática de role pelo Glue falhou por propagação de trust policy. Resolvido criando a role manualmente antes de associá-la ao crawler.

**Por que 3 tabelas separadas e não uma tabela particionada?**
O Crawler agrupa por padrão pastas com schema idêntico em uma única tabela particionada. Para clareza didática e separação lógica por indicador, configurado com 3 data sources explícitos.

**Por que `severity: warn` no teste de `selic_taxa`, e não `error`?**
O teste de qualidade identificou um caso real: a Selic é publicada com defasagem em relação ao dólar, deixando o dia mais recente nulo até a atualização oficial. Isso é comportamento esperado do negócio, não uma falha — travar o pipeline por isso ensinaria a ignorar alertas. `warn` mantém a visibilidade sem quebrar a execução.

## Governança de custo

Projeto desenhado para operar dentro do free tier / custo desprezível:
- S3: dentro do free tier
- Glue Data Catalog: gratuito até 1M de objetos/requisições por mês
- Athena: sem free tier fixo, mas custo por query é próximo de zero dado o volume do projeto
- AWS Budget configurado com alerta de gasto zero (qualquer valor acima de USD 0,01)

## Aprendizados principais

- Arquitetura medallion aplicada de ponta a ponta, não só em teoria
- Tratamento de granularidades diferentes em séries temporais (join com `date_trunc`)
- Testes de qualidade como ferramenta de descoberta de comportamento real do dado, não só validação de schema
- Depuração de problemas reais de infraestrutura cloud (IAM trust policy, formato de arquivo, configuração de ambiente)

## Próximos passos

- [ ] Documentação automática via `dbt docs generate`
- [ ] Ingestão incremental (evitar reprocessamento total a cada execução)
- [ ] Agendamento automatizado (Airflow ou EventBridge + Lambda)
