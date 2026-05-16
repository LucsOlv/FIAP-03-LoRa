# Assistente Medico Inteligente - FIAP Fase 3

Projeto demonstrativo de assistente medico com fine-tuning LoRA, LangChain/LangGraph, RAG, base estruturada simulada, guardrails, auditoria e validacao humana obrigatoria.

> Uso exclusivamente educacional. Nao utilizar para diagnostico, prescricao ou decisao clinica real.

## Requisitos

- Python 3.10+
- Ambiente com `pip`
- GPU CUDA/ROCm recomendada para o fine-tuning LoRA

No ambiente atual foi identificado Python 3.12, mas `pip` pode nao estar instalado no Python do sistema. Instale `python3-pip` ou use um virtualenv/conda antes de instalar as dependencias.

## Instalacao

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
cp .env.example .env
```

## Preparar Dataset

```bash
medical-assistant prepare-data
```

O arquivo final sera gerado em `data/processed/fine_tuning.jsonl`.

Para incluir os datasets externos ja baixados em `data/raw/`:

```bash
medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa
```

Para um teste rapido com limites por fonte:

```bash
medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa \
  --max-medquad-records 5000 \
  --max-pubmedqa-pqal-records 500 \
  --max-pubmedqa-pqaa-records 5000 \
  --max-pubmedqa-pqau-records 0
```

O pipeline tambem gera `fine_tuning_validation.jsonl`, `fine_tuning_test.jsonl`,
`eval_medquad.jsonl`, `eval_pubmedqa.jsonl` e `dataset_manifest.json`.

## Fine-tuning LoRA

O modo completo exige adapter treinado:

```bash
sudo bash scripts/setup_rocm_access.sh server
bash scripts/install_pytorch_rocm.sh
python scripts/capture_training_env.py
python scripts/train_lora.py
medical-assistant check-training
```

Detalhes do preparo AMD/ROCm estao em `docs/gpu_rocm_setup.md`.

Para validar apenas configuracao/dataset sem baixar modelo nem treinar:

```bash
python scripts/train_lora.py --dry-run --allow-cpu-smoke-test --max-records 2 --max-steps 1
```

O adapter esperado fica em `models/adapters/medical-lora`.
Para usar o modelo base com o adapter na geracao da resposta, defina
`ENABLE_MODEL_GENERATION=1`. Sem essa variavel, ou sem adapter treinado, a demo
usa o gerador local deterministico.

## Executar CLI

```bash
medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
```

## Auditoria

```bash
medical-assistant list-audit --type interaction --limit 20
medical-assistant list-audit --audit-id <audit_id>
```

Os eventos sao gravados por padrao em `outputs/audit/interactions.jsonl`.
Para a entrega academica, mantenha somente dados simulados e limpe evidencias
temporarias que nao forem usadas no relatorio final.

## Indexar Protocolos

```bash
python scripts/ingest_protocols.py
```

O script cria `outputs/vector_store/protocol_index_manifest.json` e, quando as
dependencias estao disponiveis, persiste o indice Chroma. Se a indexacao por
embeddings falhar, o sistema continua usando ranking lexical com score e rank.

## Executar Streamlit

```bash
streamlit run app/streamlit_app.py
```

## Fluxo Atual e Arquivos Principais

O fluxo atual da interface, o carregamento do modelo em memoria, o chat de
atendimento, a tela de verificacao e o papel dos arquivos principais estao
documentados em `docs/fluxo_e_arquivos.md`.

## Testes

```bash
pytest
```

## Estrutura

- `src/medical_assistant`: nucleo da aplicacao
- `data/protocols`: protocolos simulados usados pelo RAG
- `data/structured`: pacientes e prontuarios simulados
- `scripts/train_lora.py`: fine-tuning LoRA
- `app/streamlit_app.py`: interface de demonstracao
- `outputs/audit/interactions.jsonl`: logs de auditoria gerados em execucao

## Roteiro de Demo

1. Preparar dataset JSONL.
2. Mostrar script de fine-tuning LoRA e adapter treinado.
3. Rodar pergunta clinica com paciente `PAC-001`.
4. Exibir resposta, fontes e flags de seguranca.
5. Validar ou rejeitar a sugestao.
6. Abrir log de auditoria e mostrar rastreabilidade.
