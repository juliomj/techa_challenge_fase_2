# Plano de Testes QA - B3 Batch Pipeline

## Escopo
Validar ponta a ponta os 8 requisitos mandatórios do desafio e a robustez operacional mínima.

## Tabela de Cenários

| ID | Objetivo | Pré-condições | Passos | Resultado Esperado | Evidência | Criticidade |
|---|---|---|---|---|---|---|
| 01 | Extração diária bem-sucedida | Credenciais AWS + internet | Rodar extractor com PETR4.SA | Script finaliza com sucesso e linhas > 0 | Log local + CloudWatch | Alta |
| 02 | Parquet gravado na raw | Cenário 01 concluído | Verificar objeto no S3 raw | Arquivo parquet presente | Console S3 / aws s3 ls | Alta |
| 03 | Particionamento raw correto | Cenário 02 | Inspecionar key | Key contém `ticker=` e `ingestion_date=` | Caminho do objeto | Alta |
| 04 | Evento S3 dispara Lambda | S3 notification ativa | Upload parquet raw | Lambda invocada automaticamente | CloudWatch Logs da Lambda | Alta |
| 05 | Lambda inicia Glue | Cenário 04 | Verificar retorno/log Lambda | `JobRunId` gerado | Logs + console Glue runs | Alta |
| 06 | Glue transforma dados | Job iniciado | Acompanhar execução no Glue | Job SUCCESS | Histórico de runs | Alta |
| 07 | Colunas renomeadas existem | Cenário 06 | Query no Athena tabela daily | `opening_price`, `closing_price`, `traded_volume` presentes | Athena result | Alta |
| 08 | Cálculo temporal existe | Cenário 06 | Query com `moving_avg_7d` etc | Colunas calculadas não nulas para datas subsequentes | Athena result | Alta |
| 09 | Agregação obrigatória existe | Cenário 06 | Query na tabela monthly | Métricas mensais presentes | Athena result | Alta |
| 10 | Refined salvo corretamente | Cenário 06 | Inspecionar S3 refined | Arquivos parquet em `daily` e `monthly` | Console S3 | Alta |
| 11 | Particionamento refined correto | Cenário 10 | Validar path | Partições `ticker/year/month` criadas | Paths e SHOW PARTITIONS | Alta |
| 12 | Glue Catalog atualizado | Cenário 06 | Abrir Glue Catalog | Tabelas no DB `b3_analytics_db` | Console Glue | Alta |
| 13 | Athena consulta com sucesso | Cenário 12 | Executar consultas SQL | Queries retornam dados | Athena query history | Alta |
| 14 | Reprocessamento sem quebra | Dados existentes | Reexecutar extractor e job | Pipeline segue funcional e sem falha crítica | Logs + outputs | Média |
| 15 | Falha em input inválido | Ambiente pronto | Rodar extractor com data inválida | Script falha com mensagem clara | stdout/stderr | Média |

## Critérios de saída
- Todos os cenários de criticidade **Alta** aprovados.
- Cenários de criticidade **Média** com comportamento esperado documentado.
- Evidências anexadas (prints/logs) para vídeo final.
