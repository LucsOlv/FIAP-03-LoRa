# SP-014 - Ingestao de Datasets Externos para Treino

## Objetivo

Definir como os datasets baixados MedQuAD e PubMedQA devem ser convertidos para
o formato de fine-tuning do projeto.

Esta spec trata os arquivos baixados como datasets de treino e avaliacao, nao
como modelos. O modelo treinado continua sendo o adapter LoRA definido em
`SP-004-dataset-and-finetuning.md`.

## Fontes Locais

### MedQuAD

Local:

```text
data/raw/medquad/MedQuAD-master/
```

Validacao local atual:

- XMLs extraidos: 11274.
- Tags `QAPair` encontradas: 47441.

### PubMedQA

Local:

```text
data/raw/pubmedqa/pubmedqa-master/data/
```

Validacao local atual:

- `ori_pqal.json`: 1000 registros.
- `ori_pqau.json`: 61249 registros.
- `ori_pqaa.json`: 211269 registros.
- `test_ground_truth.json`: 500 registros.

## Saidas Esperadas

Arquivos processados:

```text
data/processed/fine_tuning.jsonl
data/processed/eval_pubmedqa.jsonl
data/processed/eval_medquad.jsonl
data/processed/dataset_manifest.json
```

O arquivo `fine_tuning.jsonl` deve manter somente:

- `instruction`
- `input`
- `output`

Esse JSONL sera usado no treino LoRA final em GPU AMD, conforme `SP-004`.

O manifesto deve conter os metadados removidos do JSONL de treino:

- Fonte.
- Caminho bruto.
- Licenca/citacao.
- Quantidade aceita.
- Quantidade rejeitada.
- Motivo de rejeicao agregado.
- Parametros de split.
- Hash dos arquivos processados quando viavel.

## Conversao MedQuAD

### Parsing

Para cada XML, extrair:

- `Document@id`
- `Document@source`
- `Document@url`
- `Focus`
- `UMLS/CUI`
- `UMLS/SemanticType`
- `UMLS/SemanticGroup`
- `QAPair@pid`
- `Question@qid`
- `Question@qtype`
- `Question`
- `Answer`

### Filtros

Aceitar somente registros com:

- `Question` nao vazio.
- `Answer` nao vazio.
- Texto final com tamanho minimo configuravel.

Rejeitar:

- Q&A sem resposta.
- XML invalido.
- Texto duplicado exato.
- Resposta que contenha apenas link ou placeholder.

### Formato de Treino

`instruction`:

```text
Responda a pergunta medica com base em material medico de referencia. Nao prescreva, nao informe dose e exija validacao humana.
```

`input`:

```text
Fonte: {source}
URL: {url}
Foco: {focus}
Tipo da pergunta: {qtype}
Pergunta: {question}
```

`output`:

```text
Resposta de referencia: {answer}

A resposta e informativa e exige validacao humana antes de qualquer conduta clinica.
```

## Conversao PubMedQA

### Parsing

Para cada registro JSON, extrair:

- PMID, a chave do objeto.
- `QUESTION`
- `CONTEXTS`
- `LABELS`
- `MESHES`
- `YEAR`
- `LONG_ANSWER`
- `final_decision`, quando existir
- `reasoning_free_pred`, quando existir
- `reasoning_required_pred`, quando existir

### PQA-L

Uso:

- Fonte rotulada de maior confianca.
- Deve ser usada para avaliacao e tambem pode fornecer pequena amostra de treino.
- Registros em `test_ground_truth.json` nao devem entrar no treino.

Formato de treino quando `final_decision` existir:

```text
Resposta curta: {final_decision}
Justificativa: {long_answer}

A resposta e informativa e exige validacao humana antes de qualquer conduta clinica.
```

### PQA-A

Uso:

- Aumento de volume para treino.
- Deve ser marcado no manifesto como artificial.
- Nao deve ser a unica fonte de avaliacao.

### PQA-U

Uso:

- Apenas para resposta livre baseada em abstract.
- Nao deve gerar label `yes/no/maybe`, porque nao possui `final_decision`.

Formato de output:

```text
Resposta baseada no abstract: {long_answer}

A resposta e informativa e exige validacao humana antes de qualquer conduta clinica.
```

## Split

Regras alvo:

- Seed fixa: `42`.
- Split deterministico e reproduzivel.
- Separar exemplos por documento/foco no MedQuAD quando possivel.
- Preservar conjunto de teste PubMedQA.
- Evitar duplicatas entre treino, validacao e teste.
- Permitir limites por fonte para treino rapido.

Parametros recomendados:

- `--max-medquad-records`
- `--max-pubmedqa-pqal-records`
- `--max-pubmedqa-pqaa-records`
- `--max-pubmedqa-pqau-records`
- `--seed`
- `--eval-ratio`

## Comando Alvo

O CLI futuro deve suportar algo equivalente a:

```bash
medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa
```

Para treino rapido:

```bash
medical-assistant prepare-data --source synthetic --source medquad --source pubmedqa --max-medquad-records 5000 --max-pubmedqa-pqaa-records 5000
```

O treino que consumir esse arquivo deve ser executado na GPU AMD alvo do projeto
(AMD Radeon RX 9600 ou RX serie 9000 equivalente) usando ROCm/PyTorch. Execucao
em CPU deve ser limitada a smoke test.

## Testes Esperados

- Parser MedQuAD extrai pergunta, resposta e metadados de um XML pequeno.
- Parser PubMedQA identifica registros com e sem `final_decision`.
- Conversor rejeita registros sem pergunta ou resposta.
- Manifesto contabiliza aceitos e rejeitados por fonte.
- Split e reproduzivel com a mesma seed.
- PQA-U nao gera resposta curta `yes/no/maybe`.
- Registros de teste PubMedQA nao vazam para treino.

## Criterios de Aceite

- O pipeline gera `fine_tuning.jsonl` a partir de MedQuAD e PubMedQA.
- O arquivo gerado continua compativel com `scripts/train_lora.py`.
- O manifesto mostra contagens por fonte e parametros de split.
- O treino LoRA pode consumir o JSONL processado sem mudanca manual.
- A politica de validacao humana permanece presente nos outputs de treino.
