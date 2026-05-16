# Relatorio Tecnico

## Objetivo

Este projeto implementa um assistente medico demonstrativo para apoiar profissionais de saude na consulta de protocolos, contextualizacao de dados clinicos simulados e sugestao de proximos passos com validacao humana obrigatoria.

## Arquitetura

O sistema e composto por:

- Pipeline de dataset para gerar JSONL de fine-tuning.
- Fine-tuning LoRA sobre modelo instrucional pequeno.
- Recuperacao de protocolos simulados para explainability.
- Fluxo LangGraph com fallback local.
- Guardrails para bloquear prescricao, dose e diagnostico definitivo.
- Auditoria em JSONL para interacoes e validacoes.
- CLI e Streamlit para demonstracao.

## Dataset

O dataset combina exemplos sinteticos em portugues com registros publicos normalizados no formato `instruction`, `input`, `output`.
O pipeline aplica mascaramento simples de email, CPF e datas, converte MedQuAD XML e PubMedQA JSON, separa treino/validacao/teste de forma deterministica e gera `data/processed/dataset_manifest.json`.

Fontes externas:

- MedQuAD em `data/raw/medquad/MedQuAD-master/`, com licenca local em `LICENSE.txt`.
- PubMedQA em `data/raw/pubmedqa/pubmedqa-master/`, com licenca local em `LICENSE`.
- PQA-L e usado como fonte rotulada e avaliacao; itens em `test_ground_truth.json` nao entram no treino.
- PQA-A e marcado no manifesto como dado artificial.
- PQA-U e usado sem gerar resposta curta `yes/no/maybe`.

Execucao completa local do pipeline externo:

- Treino: 182.650 registros em `data/processed/fine_tuning.jsonl`.
- Validacao: 22.817 registros em `data/processed/fine_tuning_validation.jsonl`.
- Teste: 22.682 registros em `data/processed/fine_tuning_test.jsonl`.
- Avaliacao MedQuAD: 1.598 registros em `data/processed/eval_medquad.jsonl`.
- Avaliacao PubMedQA: 500 registros em `data/processed/eval_pubmedqa.jsonl`.

Contagens de origem registradas no manifesto:

- MedQuAD aceitos: 16.407.
- MedQuAD rejeitados sem resposta: 31.034.
- MedQuAD duplicados exatos rejeitados: 30.
- PubMedQA aceitos para treino/split: 211.769.
- Exemplos sinteticos aceitos: 3.

Hashes SHA-256 dos arquivos processados estao em `data/processed/dataset_manifest.json`.

## Fine-tuning

O script `scripts/train_lora.py` usa `transformers`, `datasets`, `peft` e `trl` para treinar um adapter LoRA. O modelo base padrao e `Qwen/Qwen2.5-0.5B-Instruct`, escolhido para viabilizar demonstracao local.

Hiperparametros configurados:

- LoRA `r=8`.
- `lora_alpha=16`.
- `lora_dropout=0.05`.
- `target_modules=["q_proj", "v_proj"]`.
- Batch por dispositivo: `1`.
- `gradient_accumulation_steps=4`.
- Epocas: `1`.
- Learning rate: `2e-4`.
- Comprimento maximo de sequencia: `1024`.

O script suporta:

- `--dry-run` para validar dataset/configuracao sem carregar modelo.
- `--allow-cpu-smoke-test` apenas para validacao minima sem GPU.
- `--max-records` e `--max-steps` para testes controlados.

O script `scripts/capture_training_env.py` gera `outputs/training_env.json` com evidencias de Python, PyTorch, CUDA/ROCm e comandos de GPU disponiveis. Na verificacao local atual:

- `rocminfo` existe, mas falha por permissao em `/dev/kfd` e grupo `render`.
- `rocm-smi` nao foi encontrado.
- PyTorch instalado: `2.12.0+cu130`.
- `torch.cuda.is_available()` retornou `false`.
- Nenhum dispositivo GPU ficou disponivel para treino nesta sessao.

O treino LoRA final ainda depende de ambiente GPU AMD/ROCm configurado com permissao de dispositivo.
O procedimento operacional para liberar os grupos `render`/`video` e reinstalar
PyTorch ROCm esta em `docs/gpu_rocm_setup.md`.

## RAG e Explainability

Os protocolos em `data/protocols` sao recuperados conforme a pergunta. A resposta inclui fontes com titulo, caminho, trecho usado, score e rank.

A camada de recuperacao tem dois modos:

- Chroma persistido em `outputs/vector_store`, gerado por `scripts/ingest_protocols.py`.
- Fallback lexical local, que pontua coincidencias no titulo, corpo e frase completa.

O manifesto `outputs/vector_store/protocol_index_manifest.json` registra o modelo de embedding usado. No ambiente local, a indexacao foi criada com `sentence-transformers/all-MiniLM-L6-v2` e backend `chroma`.

## LangGraph

O fluxo decisorio executa a resposta via LangGraph quando a biblioteca esta instalada. Caso contrario, usa fallback local equivalente, mantendo a demo funcional.

Nos implementados:

- `intake`
- `load_patient`
- `retrieve_protocols`
- `generate_draft`
- `safety_gate`
- `blocked`, `urgent_alert` ou `ok`
- `audit_interaction`
- `finish`

Cada resposta registra `graph_steps`, permitindo explicar o caminho executado.

## Seguranca

O assistente:

- Exige validacao humana em todas as respostas.
- Bloqueia pedidos de prescricao, dose exata e diagnostico definitivo.
- Emite alerta para contextos urgentes.
- Registra auditoria com `audit_id`, fontes, flags e decisao de validacao.
- Normaliza acentos e usa padroes de risco para reduzir falsos negativos simples.

## Testes

Ultima execucao local:

```text
.venv/bin/pytest
27 passed
```

Cobertura atual: dataset, parsers MedQuAD/PubMedQA, split deterministico, guardrails, auditoria, fluxo LangGraph, integracao opcional de modelo e recuperacao de fontes.

As evidencias consolidadas de comandos, saidas e bloqueios de ambiente estao em
`docs/evidencias_execucao.md`.

## Limitacoes

O projeto nao e um sistema clinico real, nao foi validado para uso assistencial e usa pacientes/protocolos simulados. O fine-tuning com dataset pequeno serve para demonstracao academica, nao para competencia medica.
