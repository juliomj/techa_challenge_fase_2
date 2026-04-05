# B3 Batch Pipeline com AWS (S3 + Lambda + Glue + Athena)

Projeto acadêmico completo para extrair, processar e consultar dados diários da B3 (ex.: PETR4.SA) com arquitetura serverless na AWS.

## 1) Visão Geral
Este repositório implementa um pipeline batch diário com camadas **raw** e **refined**:
- Extração via `yfinance` (Python)
- Ingestão de raw em Parquet no S3 com partição diária
- Trigger automático: S3 -> Lambda -> Glue Job
- ETL em Glue/PySpark com:
  - renomeação de colunas,
  - cálculo temporal (diferença diária, % variação, média móvel 7d),
  - agregação mensal por ticker
- Catalogação automática no Glue Catalog (`b3_analytics_db`)
- Consulta SQL no Athena

## 2) Arquitetura
Consulte `docs/architecture.md` para descrição completa e diagrama ASCII.

## 3) Fluxo do Pipeline
1. Executar `extract_b3_data.py` para PETR4.SA.
2. Script salva Parquet local e envia para `s3://<bucket>/raw/b3_quotes/...`.
3. Evento no S3 aciona Lambda `tc-b3-start-glue-job`.
4. Lambda chama `start_job_run` no Glue `tc-b3-refined-job`.
5. Glue processa e grava:
   - `refined/b3_quotes/daily/`
   - `refined/b3_quotes/monthly/`
6. Tabelas no Glue Catalog ficam disponíveis ao Athena.

## 4) Estrutura do Projeto
```text
b3-batch-pipeline/
  README.md
  requirements.txt
  .gitignore
  src/
    extractor/
      extract_b3_data.py
    lambda/
      lambda_trigger_glue.py
    glue/
      glue_etl_b3_refined.py
    utils/
      config.py
      logger.py
  infra/
    terraform/
      main.tf
      variables.tf
      outputs.tf
      iam.tf
      s3.tf
      lambda.tf
      glue.tf
      athena.tf
      terraform.tfvars.example
  sql/
    athena_queries.sql
  docs/
    architecture.md
    test_plan.md
    presentation_script.md
```

## 5) Pré-requisitos
- Python 3.11+
- AWS CLI configurado (`aws configure`)
- Terraform >= 1.5
- Permissões IAM para criar S3, Lambda, Glue, Athena, IAM Roles

## 6) Configuração AWS
- Região adotada no projeto: **sa-east-1**
- Banco Glue Catalog: **b3_analytics_db**
- Bucket padrão: `tc-b3-batch-data-<suffix>`

## 7) Instalação local
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 8) Deploy da infraestrutura (Terraform)
```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# edite bucket_suffix e paths
terraform init
terraform plan
terraform apply
```

## 9) Upload dos scripts
- O Terraform já sobe `src/glue/glue_etl_b3_refined.py` para `s3://<bucket>/scripts/glue/...` usando `aws_s3_object`.
- A Lambda exige zip manual (ver seção 10).

## 10) Empacotamento da Lambda
Na raiz do projeto:
```bash
mkdir -p dist
cd src/lambda
zip -j ../../dist/lambda_trigger_glue.zip lambda_trigger_glue.py
cd ../../infra/terraform
terraform apply
```

## 11) Execução da extração
Exemplo com PETR4.SA:
```bash
python src/extractor/extract_b3_data.py \
  --ticker PETR4.SA \
  --start-date 2024-01-01 \
  --end-date 2024-12-31 \
  --bucket tc-b3-batch-data-123456789012 \
  --prefix raw/b3_quotes \
  --region sa-east-1 \
  --upload-s3
```

## 12) Validação no Glue e Athena
1. Verifique no Glue Job que a execução ficou `Succeeded`.
2. Verifique no Glue Catalog as tabelas:
   - `b3_refined_daily`
   - `b3_refined_daily_monthly`
   > Observação: a tabela mensal é derivada automaticamente como `<GLUE_TABLE>_monthly`.
3. Rode as queries do arquivo `sql/athena_queries.sql`.

## 13) Queries de exemplo
Veja `sql/athena_queries.sql` para:
- consulta simples 20 linhas
- filtro PETR4.SA
- filtro por data com ordenação desc
- moving average 7d
- agregação mensal
- validação de partições

## 14) Troubleshooting
- **Lambda não dispara**: validar `aws_s3_bucket_notification` e `aws_lambda_permission`.
- **Glue falha por permissão**: revisar role do Glue e acesso S3/Glue Catalog.
- **Athena sem dados**: rodar `MSCK REPAIR TABLE` e conferir partições.
- **Sem dados do yfinance**: validar ticker e janela de datas; script possui retry automático.

## 15) Próximos passos
- Agendamento automático diário (EventBridge + Lambda extractor)
- Incremental inteligente por último dia útil
- Monitoria com alertas CloudWatch (falhas Glue/Lambda)
- Dashboards em QuickSight

## 16) Ajustes Manuais Necessários
1. Definir `bucket_suffix` único em `terraform.tfvars`.
2. Gerar zip da Lambda em `dist/lambda_trigger_glue.zip` antes do `terraform apply` final.
3. Validar que o upload do script Glue em `scripts/glue/` ocorreu.
4. Se tabela não aparecer imediatamente no Athena, executar `MSCK REPAIR TABLE`.
5. Confirmar que o usuário/role de execução possui permissões IAM para todos os serviços.

## 17) Critérios de aceite (resumo)
- Todos os 8 requisitos obrigatórios atendidos e demonstráveis.
- Plano de testes em `docs/test_plan.md`.
- Roteiro de apresentação em `docs/presentation_script.md`.
