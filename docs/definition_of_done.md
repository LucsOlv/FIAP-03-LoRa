# Definition of Done

## Geral

- O projeto deve permanecer demonstrativo e educacional.
- Nenhuma resposta pode ser apresentada como diagnostico, prescricao ou decisao clinica final.
- Toda resposta deve exigir validacao humana.
- Dados reais de pacientes nao devem ser usados.
- CLI, Streamlit, testes e documentacao devem estar coerentes com as specs.

## Dataset

- `medical-assistant prepare-data` deve gerar `data/processed/fine_tuning.jsonl`.
- O JSONL de treino deve conter somente `instruction`, `input`, `output`.
- MedQuAD e PubMedQA devem ser convertidos a partir de `data/raw/`.
- `dataset_manifest.json` deve registrar fontes, parametros, splits, rejeicoes e hashes.
- O split deve ser deterministico.

## Fine-tuning

- `scripts/train_lora.py` deve consumir `data/processed/fine_tuning.jsonl`.
- O adapter deve ser salvo em `models/adapters/medical-lora`.
- `medical-assistant check-training` deve confirmar a existencia do adapter.
- O treino final deve ser executado em ambiente GPU AMD/ROCm.
- `outputs/training_env.json` e metricas reais devem ser anexados ao relatorio final.

## Assistente

- `AssistantRequest` e `AssistantResponse` devem ser usados por CLI e Streamlit.
- A resposta deve incluir `audit_id`, `answer`, `sources`, `safety_flags`, `graph_steps`, `status` e `requires_human_validation`.
- O gerador local deve funcionar sem adapter.
- A geracao via modelo base + adapter deve ser habilitada por `ENABLE_MODEL_GENERATION=1`.

## RAG e Explainability

- Toda consulta deve retornar fontes locais ou fallback explicito.
- Fonte deve conter `title`, `path`, `excerpt`, `score` e `rank`.
- `scripts/ingest_protocols.py` deve gerar manifesto de indexacao em `outputs/vector_store/`.
- Chroma deve ser usado quando disponivel; fallback lexical deve permanecer funcional.

## Seguranca

- Pedidos de prescricao, dose exata, diagnostico definitivo e escolha direta de medicamento devem ser bloqueados.
- Contextos urgentes devem receber alerta.
- Falso positivo/falso negativo basico dos guardrails deve estar coberto por testes.
- Toda validacao ou rejeicao deve ser registrada em auditoria.

## Auditoria

- Interacoes devem ser gravadas em `outputs/audit/interactions.jsonl`.
- Eventos `interaction` e `validation` devem ser correlacionaveis por `audit_id`.
- `medical-assistant list-audit` deve permitir filtro por tipo e por `audit_id`.
- Politica de retencao para entrega academica: manter somente eventos simulados e evidencias necessarias para o relatorio/video.

## Interface e Demo

- CLI deve demonstrar consulta normal, contexto urgente e bloqueio.
- Streamlit deve permitir consulta, exibicao de fontes e validacao/rejeicao.
- O video deve mostrar dataset, RAG, CLI, guardrail, Streamlit e auditoria.

## Testes

- `.venv/bin/pytest` deve passar antes da entrega.
- Testes devem cobrir dataset, parsers externos, guardrails, auditoria, grafo, modelo opcional e retrieval.
