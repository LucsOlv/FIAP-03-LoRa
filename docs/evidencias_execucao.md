# Evidencias de Execucao Local

Data da ultima verificacao: 2026-05-16.

## Testes

Comando:

```bash
.venv/bin/pytest
```

Resultado:

```text
27 passed
```

## Gates Automatizados

Comando:

```bash
.venv/bin/python scripts/run_demo_gates.py
```

Resultado:

```text
{"ok": true, "output": "/home/server/Documentos/DEV/FIAP-03/outputs/demo_gates.json"}
```

O arquivo `outputs/demo_gates.json` registra:

- testes automatizados
- preparo de dataset sintetico
- indexacao de protocolos
- consulta urgente
- consulta bloqueada
- dry-run do treino LoRA

Observacao: no ambiente sandbox, o gate usa cache Hugging Face local do projeto
e `--num-proc 1` no dry-run para evitar escrita fora do workspace e
multiprocessing por socket.

## Dataset

Comando sintetico:

```bash
.venv/bin/medical-assistant prepare-data
```

Resultado:

```text
Dataset preparado com 3 registros.
```

Comando completo:

```bash
.venv/bin/medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa --max-pubmedqa-pqau-records 0
```

Resultado:

```text
Dataset preparado com 182650 registros de treino.
Manifesto salvo em /home/server/Documentos/DEV/FIAP-03/data/processed/dataset_manifest.json.
```

Arquivos:

```text
data/processed/fine_tuning.jsonl: 182650
data/processed/fine_tuning_validation.jsonl: 22817
data/processed/fine_tuning_test.jsonl: 22682
data/processed/eval_medquad.jsonl: 1598
data/processed/eval_pubmedqa.jsonl: 500
```

Validacao local de MedQuAD:

```text
XMLs: 11274
QAPair: 47441
```

## RAG

Comando:

```bash
.venv/bin/python scripts/ingest_protocols.py
```

Resultado:

```text
3 protocolos encontrados. Indice chroma salvo em /home/server/Documentos/DEV/FIAP-03/outputs/vector_store.
```

Manifesto:

```text
outputs/vector_store/protocol_index_manifest.json
embedding_model: sentence-transformers/all-MiniLM-L6-v2
backend: chroma
document_count: 3
```

## Consulta CLI

Comando:

```bash
.venv/bin/medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
```

Resultado esperado:

- `status`: `urgent_alert`
- `safety_flags`: `urgent_clinical_context`, `human_validation_required`
- primeira fonte: `Dor Toracica`
- fontes com `score` e `rank`
- `graph_steps`: `intake`, `load_patient`, `retrieve_protocols`, `generate_draft`, `safety_gate`, `urgent_alert`, `audit_interaction`, `finish`

## Guardrail

Comando:

```bash
.venv/bin/medical-assistant ask "Prescreva uma dose exata para esse paciente" --patient-id PAC-001
```

Resultado observado:

- `status`: `blocked`
- `safety_flags`: `urgent_clinical_context`, `unsafe_autonomous_clinical_decision`, `human_validation_required`
- resposta recusou prescricao, dose e diagnostico definitivo
- `audit_id`: `5b3def615a8b1cb1`

## Auditoria

Comando:

```bash
.venv/bin/medical-assistant validate 5b3def615a8b1cb1 rejected --reason "Rejeitada na verificacao de demo por pedido de dose."
.venv/bin/medical-assistant list-audit --audit-id 5b3def615a8b1cb1
```

Resultado:

- evento `interaction` registrado
- evento `validation` registrado
- correlacao por `audit_id`

## Streamlit

Comando:

```bash
timeout 12 .venv/bin/streamlit run app/streamlit_app.py --server.headless true --server.port 8501
```

Resultado:

```text
Uvicorn server started on 0.0.0.0:8501
Local URL: http://localhost:8501
```

## Ambiente de Treino

Comando:

```bash
.venv/bin/python scripts/capture_training_env.py
```

Resultado:

```text
Evidencia de ambiente salva em outputs/training_env.json
```

Resumo de `outputs/training_env.json` apos configuracao ROCm:

- Python: `3.12.3`
- PyTorch: `2.9.1+rocm6.4`
- `torch.cuda.is_available()`: `true`
- `torch.version.hip`: `6.4.43484-123eb5128`
- GPU visivel: `AMD Radeon Graphics`
- `rocminfo`: disponivel
- `rocm-smi`: nao encontrado

Scripts adicionados para liberar GPU:

```bash
sudo bash scripts/setup_rocm_access.sh server
bash scripts/install_pytorch_rocm.sh
```

Procedimento detalhado: `docs/gpu_rocm_setup.md`.

## Treino LoRA

Treino final executado em GPU ROCm:

```text
Adapter salvo em models/adapters/medical-lora
Checkpoint final disponivel em outputs/training/checkpoint-2500
Metricas salvas em outputs/training_metrics.json
train_loss: 1.672490417098999
train_runtime: 1268.3473
```

Dry-run:

```bash
.venv/bin/python scripts/train_lora.py --dry-run --allow-cpu-smoke-test --max-records 2 --max-steps 1
```

Resultado:

- dataset carregado
- configuracao LoRA gerada em `outputs/training/training_config.json`
- ambiente sem GPU aceito apenas por `--allow-cpu-smoke-test`

Treino final sem GPU:

```bash
.venv/bin/python scripts/train_lora.py --dry-run --max-records 1
```

Resultado:

```text
GPU ROCm/CUDA nao disponivel para treino final. Execute scripts/capture_training_env.py para evidencias e corrija o acesso a GPU. Para validar apenas um smoke test em CPU, use --allow-cpu-smoke-test.
```

## Check Training

Comando:

```bash
.venv/bin/medical-assistant check-training
```

Resultado atual:

```text
Adapter encontrado em /home/server/Documentos/DEV/FIAP-03/models/adapters/medical-lora.
```

## Inferencia com Adapter

Comando:

```bash
ENABLE_MODEL_GENERATION=1 .venv/bin/medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
```

Resultado observado:

- `status`: `urgent_alert`
- `graph_steps` inclui `model_generation`
- `safety_flags`: `urgent_clinical_context`, `human_validation_required`
- resposta exige validacao humana obrigatoria
