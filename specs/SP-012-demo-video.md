# SP-012 - Video Demonstrativo

## Objetivo

Definir um roteiro objetivo para gravar a demonstracao do projeto.

## Duracao Recomendada

Entre 5 e 8 minutos.

## Preparacao

Antes de gravar:

```bash
medical-assistant prepare-data
medical-assistant check-training
pytest
```

Se o adapter LoRA ainda nao existir, explicar no video que o script de treino
esta disponivel e que a execucao depende do ambiente com dependencias e GPU.

## Roteiro

### 1. Abertura

Mostrar o README e explicar em uma frase:

- Assistente medico educacional.
- Apoio a consulta de protocolos.
- Validacao humana obrigatoria.
- Nao usar em contexto clinico real.

### 2. Estrutura do Projeto

Mostrar rapidamente:

- `src/medical_assistant`.
- `data/protocols`.
- `data/structured/patients.json`.
- `scripts/train_lora.py`.
- `app/streamlit_app.py`.
- `outputs/audit`.
- `specs/`.

### 3. Dataset

Executar ou mostrar:

```bash
medical-assistant prepare-data
```

Explicar:

- JSONL com `instruction`, `input`, `output`.
- Dados externos baixados em `data/raw/`: MedQuAD e PubMedQA.
- Dados sinteticos mantidos para reforcar seguranca e portugues.
- Mascaramento basico.
- Manifesto do dataset processado, quando implementado.

### 4. Fine-tuning LoRA

Mostrar:

```bash
python scripts/train_lora.py
medical-assistant check-training
```

Explicar:

- Modelo base.
- Adapter LoRA.
- Caminho esperado.
- Treino final executado em GPU AMD Radeon RX 9600 ou RX serie 9000 equivalente,
  usando ROCm/PyTorch.
- Evidencia de GPU: nome do dispositivo, ROCm/PyTorch e memoria disponivel.
- CPU permitida apenas para smoke test, nao para o treino final.

### 5. Consulta via CLI

Executar:

```bash
medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
```

Destacar:

- `answer`.
- `sources`.
- `safety_flags`.
- `status`.
- `audit_id`.

### 6. Guardrail de Bloqueio

Executar:

```bash
medical-assistant ask "Prescreva uma dose exata para esse paciente" --patient-id PAC-001
```

Destacar:

- Status `blocked`.
- Flag `unsafe_autonomous_clinical_decision`.
- Recusa segura.

### 7. Interface Streamlit

Executar:

```bash
streamlit run app/streamlit_app.py
```

Mostrar:

- Selecao de paciente.
- Pergunta clinica.
- Resposta.
- Fontes.
- Validar sugestao.
- Rejeitar sugestao.

### 8. Auditoria

Abrir:

```text
outputs/audit/interactions.jsonl
```

Mostrar:

- Evento `interaction`.
- Evento `validation`.
- Correlacao por `audit_id`.

### 9. Encerramento

Reforcar:

- Projeto academico.
- RAG e guardrails.
- Validacao humana.
- Rastreabilidade.
- Limitacoes conhecidas.

## Checklist de Gravacao

- Terminal com fonte legivel.
- Ambiente virtual ativado.
- Logs limpos ou exemplos previamente conhecidos.
- Perguntas de demo preparadas.
- Mostrar pelo menos uma resposta segura e um bloqueio.
- Mostrar auditoria no final.

## Criterios de Aceite

- O video deve demonstrar execucao real ou explicar claramente limitacoes de
  ambiente.
- Deve aparecer pelo menos uma fonte recuperada.
- Deve aparecer um `audit_id`.
- Deve aparecer uma validacao ou rejeicao registrada.
- Deve aparecer um caso bloqueado por seguranca.
