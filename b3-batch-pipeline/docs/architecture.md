# Arquitetura do Projeto B3 Batch Pipeline

## 1. Visão de contexto
Este projeto implementa um pipeline **batch diário** para dados de ações da B3, coletando preços via `yfinance` (ex.: `PETR4.SA`) e processando em AWS até disponibilizar consultas SQL no Athena.

## 2. Fluxo end-to-end
1. Script Python extrai dados diários e grava Parquet no S3 em `raw/` com partição `ingestion_date`.
2. Evento `ObjectCreated` do S3 dispara Lambda.
3. Lambda valida o prefixo raw e chama `start_job_run` no Glue.
4. Glue ETL (PySpark) lê raw, transforma (renomeação, cálculos temporais e agregação mensal) e grava em `refined/`.
5. Glue atualiza/gera tabelas no Glue Catalog (`b3_analytics_db`).
6. Athena consulta tabelas externas catalogadas.

## 3. Diagrama ASCII
```text
+-------------------+        parquet/raw         +---------------------------+
| Extractor Python  |--------------------------->| S3 Data Lake              |
| yfinance (PETR4)  |                            | raw/b3_quotes/...         |
+---------+---------+                            +-------------+-------------+
          |                                                     |
          | local parquet + upload                              | S3:ObjectCreated
          v                                                     v
+-------------------+                                +-------------------------+
| CloudWatch Logs   |                                | AWS Lambda              |
| extractor logs    |                                | tc-b3-start-glue-job    |
+-------------------+                                +------------+------------+
                                                                  |
                                                                  | start_job_run
                                                                  v
                                                       +------------------------+
                                                       | AWS Glue Job (PySpark) |
                                                       | tc-b3-refined-job      |
                                                       +------------+-----------+
                                                                    |
                             refined parquet daily/monthly          |
                                                                    v
                                                       +------------------------+
                                                       | S3 refined/            |
                                                       +------------+-----------+
                                                                    |
                                                                    | enableUpdateCatalog
                                                                    v
                                                       +------------------------+
                                                       | Glue Catalog DB        |
                                                       | b3_analytics_db        |
                                                       +------------+-----------+
                                                                    |
                                                                    | SQL
                                                                    v
                                                       +------------------------+
                                                       | Amazon Athena          |
                                                       +------------------------+
```

## 4. Responsabilidades dos componentes
- **S3**: armazenamento raw/refined, particionamento físico, trigger de evento.
- **Lambda**: orquestração leve (somente inicia Glue Job com argumentos).
- **Glue Job**: transformação, cálculos temporais, agregação mensal, escrita em refined e atualização de catálogo.
- **Glue Catalog**: metadados e tabelas externas.
- **Athena**: camada de consumo SQL sem servidor.
- **Nomenclatura de tabelas**: `b3_refined_daily` (daily) e `b3_refined_daily_monthly` (monthly).

## 5. Particionamento
- **Raw**: `raw/b3_quotes/ticker=<ticker>/ingestion_date=YYYY-MM-DD/*.parquet`.
- **Refined daily**: `refined/b3_quotes/daily/ticker=<ticker>/year=YYYY/month=MM/*.parquet`.
- **Refined monthly**: `refined/b3_quotes/monthly/ticker=<ticker>/year=YYYY/month=MM/*.parquet`.

## 6. ingestion_date x reference_date
- **ingestion_date**: dia em que o pipeline ingeriu/processou os dados (controle operacional).
- **reference_date**: data de mercado (pregão) do ativo (uso analítico).

## 7. Idempotência e reprocessamento
- Deduplicação no Glue por chave `ticker + reference_date + ingestion_date`.
- Reprocessamento possível via:
  - nova execução do extractor para faixa histórica;
  - acionamento manual do Glue com `--PROCESS_DATE` específico;
  - `MSCK REPAIR TABLE` no Athena caso necessário.

## 8. Trade-offs e decisões arquiteturais
- **Glue em vez de EC2/EMR**: menor operação e aderência acadêmica.
- **Parquet particionado**: performance em Athena e menor custo.
- **Lambda mínima**: reduz acoplamento e atende requisito explicitamente.
- **Dataset mensal separado**: comprova sumarização sem ambiguidade em banca.

## 9. Operação e custo
- Custos principais: armazenamento S3, execução Glue (DPU), consultas Athena (scan).
- Otimizações: filtros por partição, compressão Parquet, agendamento diário enxuto.
