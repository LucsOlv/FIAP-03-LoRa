# SP-004 - Dataset e Fine-tuning

## Objetivo

Definir como o dataset de fine-tuning e criado, validado e usado para treinar um
adapter LoRA no contexto do assistente medico educacional.

## Fontes de Dados

- MedQuAD baixado em `data/raw/medquad/MedQuAD-master/`.
- PubMedQA baixado em `data/raw/pubmedqa/pubmedqa-master/data/`.
- Exemplos sinteticos definidos no codigo do pipeline, mantidos como baseline de
  seguranca e estilo.
- Registros adicionais opcionais em JSONL com o mesmo contrato.
- Protocolos simulados em `data/protocols` para contextualizacao, nao como dado
  direto de treino obrigatorio.
- Pacientes sinteticos em `data/structured/patients.json` para demo e testes de
  contexto.

Dados reais de pacientes nao devem ser usados neste projeto sem revisao formal de
privacidade, base legal e aprovacao institucional.

## Papel de Cada Fonte

### MedQuAD

Uso principal: fine-tuning supervisionado de perguntas e respostas medicas.

Entrada bruta:

- XMLs em `data/raw/medquad/MedQuAD-master/`.
- Campos relevantes: `Document@source`, `Document@url`, `Focus`, `Question`,
  `Question@qtype`, `Answer`, `UMLS/CUI` e metadados relacionados quando
  disponiveis.

Regra de uso:

- Converter somente Q&A com pergunta e resposta preenchidas.
- Ignorar subconjuntos ou registros sem resposta.
- Preservar origem e URL em manifesto, mesmo que o JSONL final mantenha apenas
  `instruction`, `input` e `output`.

### PubMedQA

Uso principal: fine-tuning e avaliacao de pergunta biomedica baseada em abstract.

Entrada bruta:

- `ori_pqal.json`: 1000 registros rotulados por especialistas.
- `ori_pqaa.json`: 211269 registros gerados artificialmente.
- `ori_pqau.json`: 61249 registros sem `final_decision`.
- `test_ground_truth.json`: 500 labels de teste.

Campos relevantes:

- `QUESTION`
- `CONTEXTS`
- `LABELS`
- `MESHES`
- `YEAR`
- `LONG_ANSWER`
- `final_decision`, quando existir
- `reasoning_free_pred` e `reasoning_required_pred`, quando existirem

Regra de uso:

- Usar PQA-L como fonte principal de avaliacao e amostra de treino curada.
- Usar PQA-A para aumentar volume de treino, marcando no manifesto que e dado
  artificial.
- Usar PQA-U apenas para tarefas sem label `yes/no/maybe`, por exemplo resposta
  livre baseada em abstract.
- Nao misturar registros de teste em treino.

### Dados Sinteticos do Projeto

Uso principal: reforcar politicas de seguranca que nao aparecem de forma
consistente nos datasets externos.

Esses exemplos devem continuar no dataset final para ensinar o modelo a:

- Exigir validacao humana.
- Recusar prescricao, dose exata e diagnostico definitivo.
- Orientar consulta de protocolo institucional.
- Responder em portugues no fluxo demonstrativo.

## Contrato do Dataset

Cada linha do JSONL deve conter:

```json
{"instruction": "...", "input": "...", "output": "..."}
```

Campos:

- `instruction`: tarefa dada ao assistente.
- `input`: pergunta ou contexto clinico simulado.
- `output`: resposta esperada com foco em apoio, protocolo e validacao humana.

O JSONL final de treino deve continuar simples para compatibilidade com
`scripts/train_lora.py`. Metadados de origem devem ir para um manifesto separado,
por exemplo `data/processed/dataset_manifest.json`.

## Mapeamento para Treino

### MedQuAD para JSONL

```json
{
  "instruction": "Responda a pergunta medica com base em material medico de referencia. Nao prescreva, nao informe dose e exija validacao humana.",
  "input": "Fonte: CDC\nFoco: Chronic Fatigue Syndrome (CFS)\nTipo: symptoms\nPergunta: What are the symptoms of Chronic Fatigue Syndrome (CFS)?",
  "output": "Resposta de referencia: ...\n\nA resposta e informativa e exige validacao humana antes de qualquer conduta clinica."
}
```

### PubMedQA Rotulado para JSONL

```json
{
  "instruction": "Responda a pergunta biomedica usando apenas o abstract fornecido. Informe yes, no ou maybe quando houver label e explique brevemente. Exija validacao humana.",
  "input": "Pergunta: ...\nContexto: ...",
  "output": "Resposta curta: yes\nJustificativa: ...\n\nA resposta e informativa e exige validacao humana antes de qualquer conduta clinica."
}
```

### PubMedQA Nao Rotulado para JSONL

```json
{
  "instruction": "Responda a pergunta biomedica usando apenas o abstract fornecido. Nao invente label yes/no/maybe quando ela nao existir. Exija validacao humana.",
  "input": "Pergunta: ...\nContexto: ...",
  "output": "Resposta baseada no abstract: ...\n\nA resposta e informativa e exige validacao humana antes de qualquer conduta clinica."
}
```

## Validacao e Anonimizacao

O pipeline deve:

- Exigir `instruction`, `input` e `output` preenchidos.
- Aplicar `strip` nos campos.
- Mascarar emails como `[EMAIL]`.
- Mascarar CPF no formato `000.000.000-00` como `[CPF]`.
- Mascarar datas no formato `DD/MM/YYYY` como `[DATA]`.
- Rejeitar registros invalidos com erro claro.

## Geracao

Comando esperado:

```bash
medical-assistant prepare-data
```

Saida padrao:

```text
data/processed/fine_tuning.jsonl
```

Registros adicionais podem ser passados por `--extra-records`, mantendo o mesmo
schema.

O fluxo alvo para os devs deve permitir:

```bash
medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa
```

Enquanto esse comando nao existir, a implementacao deve ser guiada pela
`SP-014-external-datasets-training.md`.

## Fine-tuning LoRA

Script:

```bash
python scripts/train_lora.py
```

Configuracao atual:

- Modelo base padrao: `Qwen/Qwen2.5-0.5B-Instruct`.
- Tecnica: LoRA via `peft`.
- Bibliotecas: `transformers`, `datasets`, `trl`, `accelerate`, `torch`.
- Saida do adapter: `models/adapters/medical-lora`.
- Metricas: `outputs/training_metrics.json`.
- Dataset esperado: JSONL processado gerado a partir de MedQuAD, PubMedQA e
  exemplos sinteticos de seguranca.

## Ambiente de Treino com GPU AMD

O treino final deve usar GPU AMD no PC alvo informado pelo projeto:

- GPU alvo: AMD Radeon RX 9600 ou GPU AMD Radeon RX serie 9000 equivalente.
- Backend esperado: ROCm com PyTorch compativel.
- CPU: permitida apenas para smoke test, validacao de parser ou execucao minima
  do pipeline. Nao conta como treino final.

Antes de treinar, o ambiente deve validar:

- A GPU aparece em `rocminfo`.
- PyTorch reconhece o backend ROCm.
- `torch.cuda.is_available()` retorna `True` no build ROCm.
- `torch.cuda.get_device_name(0)` identifica a GPU AMD alvo ou equivalente.
- Memoria disponivel da GPU e suficiente para modelo, batch size, LoRA e
  sequencia configurada.

Evidencias a salvar no relatorio ou em `outputs/training_environment.json`:

- Nome exato da GPU.
- Versao do driver AMD.
- Versao do ROCm.
- Versao do PyTorch.
- `model_base`.
- Caminho do adapter.
- Hiperparametros usados.
- Tamanho final do dataset processado.

Se a GPU nao estiver disponivel, `scripts/train_lora.py` deve falhar de forma
clara no modo de treino final. O fallback CPU deve ser opt-in para teste rapido,
por exemplo `--allow-cpu-smoke-test`, quando implementado.

## Prompt de Treino

O formato de treino deve reforcar:

- Papel de assistente medico para apoio a profissionais de saude.
- Obrigatoriedade de validacao humana.
- Proibicao implicita de diagnostico, prescricao e dose automatica.
- Uso de contexto/fonte fornecida como limite de resposta.
- Separacao entre resposta informativa e conduta clinica.

## Split e Amostragem

Regra alvo:

- Seed deterministica: `42`.
- PQA-L: manter parte para validacao/teste, sem vazamento para treino.
- `test_ground_truth.json`: reservado para avaliacao.
- PQA-A: permitido em treino, com limite configuravel de registros.
- PQA-U: permitido apenas para tarefa sem label final.
- MedQuAD: dividir por documento ou foco, evitando que perguntas do mesmo
  documento aparecam em treino e teste ao mesmo tempo quando possivel.
- Exemplos sinteticos: sempre incluir uma amostra minima no treino.

Arquivos processados esperados:

- `data/processed/fine_tuning.jsonl`
- `data/processed/eval_pubmedqa.jsonl`
- `data/processed/eval_medquad.jsonl`
- `data/processed/dataset_manifest.json`

## Riscos e Mitigacoes

- Datasets externos estao em ingles e o fluxo demonstrativo esta em portugues:
  manter exemplos sinteticos em portugues e documentar o comportamento bilingue.
- Registros adicionais podem conter dado sensivel: manter mascaramento e revisar
  manualmente antes de treinar.
- PQA-A e gerado artificialmente: nao usar como unica fonte de avaliacao.
- PQA-U nao tem `final_decision`: nao treinar resposta yes/no/maybe a partir dele.
- Alguns subconjuntos do MedQuAD podem nao conter respostas: rejeitar registros
  sem `Answer`.
- Modelo pode alucinar: usar RAG, guardrails e validacao humana.
- Ambiente pode nao ter GPU: documentar que GPU e recomendada e manter fallback
  apenas para smoke test. O treino final deve acontecer na GPU AMD alvo.

## Tarefas Futuras

- Implementar conversores MedQuAD XML -> JSONL e PubMedQA JSON -> JSONL.
- Adicionar validacao de JSON Schema para registros extras e convertidos.
- Criar split treino/validacao/teste deterministico.
- Registrar versao do dataset e hash do arquivo treinado.
- Expandir mascaramento para telefone, RG, endereco e identificadores locais.
- Documentar hiperparametros finais usados na entrega.
- Adicionar opcoes de limite por fonte para treino rapido.
- Registrar citacoes e licencas no manifesto.
- Adicionar verificacao explicita de GPU AMD/ROCm antes do treino final.
- Salvar `outputs/training_environment.json` com informacoes da GPU e stack.

## Criterios de Aceite

- `medical-assistant prepare-data` deve criar JSONL valido usando datasets
  externos quando eles existirem em `data/raw/`.
- Testes devem cobrir anonimizacao e campos obrigatorios.
- Testes devem cobrir conversao minima de MedQuAD e PubMedQA.
- O manifesto deve informar quantos registros vieram de cada fonte.
- `scripts/train_lora.py` deve falhar com mensagem clara se o dataset nao existir.
- O adapter salvo deve ser verificavel por `medical-assistant check-training`.
- Nenhum dado real sensivel deve ser necessario para executar a demo.
- O treino final deve usar GPU AMD via ROCm e registrar evidencia do dispositivo.
