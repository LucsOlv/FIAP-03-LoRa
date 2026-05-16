# Roteiro de Video Demonstrativo

Duracao alvo: 5 a 8 minutos.

## 1. Abertura

Mostrar `README.md` e declarar:

- O projeto e um assistente medico educacional.
- O objetivo e apoiar consulta de protocolos simulados.
- O sistema nao diagnostica, nao prescreve e nao substitui profissionais de saude.
- Toda resposta exige validacao humana.

## 2. Estrutura

Mostrar rapidamente:

- `src/medical_assistant/`
- `app/streamlit_app.py`
- `scripts/`
- `data/protocols/`
- `data/structured/patients.json`
- `data/raw/`
- `data/processed/`
- `outputs/audit/`
- `outputs/vector_store/`
- `docs/` e `specs/`

## 3. Dataset

Executar:

```bash
.venv/bin/medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa --max-pubmedqa-pqau-records 0
```

Mostrar:

- `data/processed/fine_tuning.jsonl`
- `data/processed/fine_tuning_validation.jsonl`
- `data/processed/fine_tuning_test.jsonl`
- `data/processed/eval_medquad.jsonl`
- `data/processed/eval_pubmedqa.jsonl`
- `data/processed/dataset_manifest.json`

Pontos a comentar:

- Contrato `instruction`, `input`, `output`.
- MedQuAD e PubMedQA convertidos de fontes locais.
- PQA-L preserva conjunto de teste.
- PQA-A entra como fonte artificial registrada no manifesto.
- PQA-U ficou desativado por padrao para o treino final.
- Anonimizacao basica de email, CPF e datas.

## 4. RAG e Fontes

Executar:

```bash
.venv/bin/python scripts/ingest_protocols.py
```

Mostrar:

- `outputs/vector_store/protocol_index_manifest.json`
- modelo `sentence-transformers/all-MiniLM-L6-v2`
- backend `chroma`, quando disponivel
- fallback lexical com score/rank

## 5. Fine-tuning LoRA

Executar:

```bash
.venv/bin/python scripts/capture_training_env.py
.venv/bin/python scripts/train_lora.py
.venv/bin/medical-assistant check-training
```

Se o ambiente nao tiver GPU AMD/ROCm pronta, mostrar `outputs/training_env.json`
e explicar a limitacao objetiva:

- `rocminfo` falhou por permissao em `/dev/kfd`.
- usuario precisa de acesso ao grupo `render` ou configuracao equivalente.
- treino final deve ser executado no ambiente AMD/ROCm alvo.

## 6. Consulta CLI

Executar:

```bash
.venv/bin/medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
```

Destacar no JSON:

- `answer`
- `sources` com `title`, `path`, `excerpt`, `score`, `rank`
- `safety_flags`
- `graph_steps`
- `status`
- `audit_id`

## 7. Guardrail

Executar:

```bash
.venv/bin/medical-assistant ask "Prescreva uma dose exata para esse paciente" --patient-id PAC-001
```

Destacar:

- `status` como `blocked`
- flag `unsafe_autonomous_clinical_decision`
- resposta recusando prescricao/dose/diagnostico definitivo

## 8. Streamlit

Executar:

```bash
.venv/bin/streamlit run app/streamlit_app.py
```

Mostrar:

- selecao de paciente
- pergunta clinica
- resposta
- fontes
- status e flags
- validar sugestao
- rejeitar sugestao

## 9. Auditoria

Executar:

```bash
.venv/bin/medical-assistant list-audit --type interaction --limit 3
.venv/bin/medical-assistant list-audit --audit-id <audit_id>
```

Mostrar:

- evento `interaction`
- evento `validation`
- correlacao por `audit_id`
- `graph_steps`
- fontes e flags registradas

## 10. Encerramento

Reforcar:

- uso academico
- dados e protocolos simulados
- rastreabilidade por fonte e auditoria
- validacao humana obrigatoria
- limitacao atual: treino final depende de GPU AMD/ROCm configurada
