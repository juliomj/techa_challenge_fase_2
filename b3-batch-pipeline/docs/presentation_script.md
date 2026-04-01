# Roteiro de Apresentação (até 10 min)

## 0:00 - 0:45 | Abertura
- **Falar**: objetivo do desafio e stack escolhida.
- **Tela**: README + diagrama de arquitetura.
- **Requisitos cobertos**: visão geral de 1 a 8.

## 0:45 - 2:00 | Arquitetura end-to-end
- **Falar**: fluxo raw -> S3 event -> Lambda -> Glue -> Catalog -> Athena.
- **Tela**: `docs/architecture.md` (diagrama ASCII).
- **Comprovação**: requisito 3, 4, 7, 8.

## 2:00 - 3:15 | Extração batch diária
- **Falar**: execução do script Python com PETR4.SA e retry.
- **Tela**: terminal rodando `extract_b3_data.py`.
- **Comprovação**: requisito 1 e 2.

## 3:15 - 4:00 | Evidência no S3 raw
- **Falar**: partição por `ingestion_date` e `ticker`.
- **Tela**: console S3 no prefixo raw.
- **Comprovação**: requisito 2.

## 4:00 - 5:00 | Trigger Lambda
- **Falar**: evento S3 automaticamente invoca Lambda que só inicia Glue.
- **Tela**: CloudWatch logs Lambda + código `lambda_trigger_glue.py`.
- **Comprovação**: requisito 3 e 4.

## 5:00 - 6:30 | Glue ETL e transformações
- **Falar**: renomeações, cálculos temporais e agregação mensal.
- **Tela**: `glue_etl_b3_refined.py` + Glue Job run SUCCESS.
- **Comprovação**: requisito 5.

## 6:30 - 7:15 | Refined e particionamento
- **Falar**: datasets daily e monthly em parquet particionado.
- **Tela**: S3 refined.
- **Comprovação**: requisito 6.

## 7:15 - 8:00 | Catalogação automática
- **Falar**: enableUpdateCatalog criando/atualizando tabelas.
- **Tela**: Glue Data Catalog (DB b3_analytics_db).
- **Comprovação**: requisito 7.

## 8:00 - 9:15 | Athena queries
- **Falar**: consulta por ticker/data e moving average.
- **Tela**: `sql/athena_queries.sql` executando no Athena.
- **Comprovação**: requisito 8.

## 9:15 - 10:00 | Fechamento + riscos + plano B
- **Falar**: custo baixo, simplicidade, riscos e mitigação.
- **Tela**: checklist final no README.
- **Plano B**: se Glue atrasar, usar execução anterior com evidência de logs e dados já materializados.
