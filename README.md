# BCB Data Pipeline

Pipeline de dados end-to-end na AWS, ingerindo indicadores econômicos do Banco Central do Brasil (API SGS), com arquitetura em camadas (medallion) e stack 100% cloud.

## Status atual

✅ Camada **raw** completa e funcional (ingestão → storage → catalogação → query)
🔜 Camada de transformação (dbt) — em planejamento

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
  Amazon Athena (queries SQL)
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
- **IAM**: usuário dedicado ao projeto + role customizada para o Glue Crawler assumir permissões de leitura no S3

## Estrutura do bucket S3

```
s3://giovanni-pipe-data-proj/
├── raw/
│   ├── dolar_comercial_venda/
│   │   └── YYYY-MM-DD.json
│   ├── taxa_selic_diaria/
│   │   └── YYYY-MM-DD.json
│   └── ipca_mensal/
│       └── YYYY-MM-DD.json
└── athena-results/
    └── (resultados de queries do Athena)
```

## Decisões técnicas e por quê

**Por que NDJSON e não JSON array formatado?**
O Athena (via Hive SerDe) espera um objeto JSON por linha. Um array JSON com indentação (`json.dump(..., indent=2)`) quebra a leitura, gerando `HIVE_CURSOR_ERROR`. Ajustado para `json.dumps()` por registro, uma linha por vez.

**Por que filtro de data (`dataInicial`/`dataFinal`) e não o endpoint `/ultimos/{n}`?**
O endpoint `ultimos` do SGS tem limite de 20 registros por chamada — insuficiente para o volume desejado. O filtro de data não tem esse limite e permite controlar o intervalo desejado (aqui, ~2 anos).

**Por que IAM role manual para o Glue Crawler?**
A criação automática de role pelo Glue falhou (`Service is unable to assume provided role — Trust Policy`), problema comum de propagação de trust policy. Resolvido criando a role manualmente (`GlueCrawlerRole-bcb`) com as políticas `AWSGlueServiceRole` e `AmazonS3FullAccess` antes de associá-la ao crawler.

**Por que 3 tabelas separadas e não uma tabela particionada?**
O Crawler, por padrão, agrupa pastas com schema idêntico sob o mesmo prefixo em uma única tabela particionada. Para fins de portfólio (clareza didática e separação lógica por indicador), o crawler foi configurado com 3 data sources explícitos, um por subpasta.

## Governança de custo

Projeto desenhado para operar dentro do free tier / custo desprezível:
- S3: dentro do free tier (uso mínimo, poucos MB)
- Glue Data Catalog: gratuito até 1M de objetos/requisições por mês
- Athena: sem free tier, mas custo por query é próximo de zero dado o volume de dado do projeto (cobrança mínima de 10MB por query)
- AWS Budget configurado com alerta de gasto zero (qualquer valor acima de USD 0,01)

## Próximos passos

- [ ] Conectar dbt (`dbt-athena`) para transformação em camadas staging → intermediate → marts
- [ ] Adicionar testes de qualidade de dado (dbt tests: not_null, unique)
- [ ] Documentação automática via `dbt docs generate`
- [ ] Avaliar ingestão incremental (evitar reprocessamento total a cada execução)
