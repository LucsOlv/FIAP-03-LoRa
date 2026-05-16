# SP-011 - Relatorio Tecnico

## Objetivo

Definir a estrutura esperada para o relatorio tecnico final do projeto.

Arquivo alvo:

```text
docs/relatorio_tecnico.md
```

## Publico

- Avaliador academico.
- Dev responsavel por defender decisoes de arquitetura.
- Pessoa que precisa reproduzir a demo.

## Estrutura Recomendada

### 1. Objetivo

Explicar o problema, o proposito educacional e a restricao de nao uso clinico
real.

### 2. Visao Geral da Solucao

Descrever CLI, Streamlit, RAG, LoRA, LangGraph, guardrails, auditoria e validacao
humana.

### 3. Arquitetura

Incluir:

- Fluxo de dados.
- Componentes principais.
- Dependencias.
- Fallbacks.
- Caminhos de arquivos importantes.

### 4. Dataset

Documentar:

- Origem sintetica.
- Origem externa: MedQuAD e PubMedQA.
- Schema JSONL.
- Anonimizacao aplicada.
- Como gerar o dataset.
- Quantidade de registros por fonte.
- Estrategia de split treino/validacao/teste.
- Citacoes e licencas.
- Limitacoes de idioma, tamanho e qualidade.

### 5. Fine-tuning

Documentar:

- Modelo base.
- Tecnica LoRA.
- Hiperparametros relevantes.
- Fontes usadas no fine-tuning: MedQuAD, PubMedQA e exemplos sinteticos.
- Criterios para incluir ou excluir PQA-L, PQA-A, PQA-U e registros MedQuAD sem
  resposta.
- Ambiente de treino: GPU AMD Radeon RX 9600 ou RX serie 9000 equivalente,
  ROCm/PyTorch, driver, memoria disponivel e evidencia de uso da GPU.
- Comando de treino.
- Caminho do adapter.
- Evidencias de execucao, quando houver.

### 6. RAG e Explainability

Documentar:

- Protocolos usados.
- Estrategia atual de recuperacao.
- Como fontes aparecem na resposta.
- Evolucao prevista para embeddings.

### 7. LangChain e LangGraph

Documentar:

- Como o grafo e chamado.
- Fallback quando LangGraph nao esta instalado.
- Fluxo alvo se houver evolucao.

### 8. Seguranca e Validacao

Documentar:

- Guardrails.
- Termos bloqueados.
- Alertas urgentes.
- Validacao humana obrigatoria.
- O que o sistema nao faz.

### 9. Auditoria

Documentar:

- Local dos logs.
- Tipos de evento.
- Exemplo de `audit_id`.
- Como validar ou rejeitar sugestoes.

### 10. Testes

Documentar:

- Testes de dataset.
- Testes de guardrails.
- Teste basico do assistente.
- Comando para rodar testes.

### 11. Como Executar

Incluir comandos:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
medical-assistant prepare-data
python scripts/train_lora.py
medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
streamlit run app/streamlit_app.py
pytest
```

### 12. Limitacoes

Explicar:

- Dados e protocolos simulados.
- Datasets externos em ingles enquanto a demo esta em portugues.
- PQA-A artificial e PQA-U sem label final.
- MedQuAD com subconjuntos sem respostas por restricoes de copyright.
- Ausencia de validacao clinica real.
- Ausencia de integracao hospitalar.
- Dependencia de ambiente ROCm/PyTorch compativel com a GPU AMD alvo para treino.

### 13. Proximos Passos

Listar evolucoes possiveis:

- RAG com embeddings persistentes.
- Prompt versionado.
- Expansao de testes de seguranca.
- Melhor UI de auditoria.
- Registro de versoes de modelo, prompt e dataset.

## Evidencias Esperadas

- Print ou trecho de CLI com resposta e fontes.
- Print do Streamlit.
- Trecho de log JSONL.
- Resultado de testes.
- Manifesto do dataset processado com contagens por fonte.
- Evidencia de treino em GPU AMD: nome da GPU, versoes ROCm/PyTorch e logs.
- Caminho do adapter LoRA ou explicacao caso treino nao tenha sido executado.

## Criterios de Aceite

- Relatorio deve ser reproduzivel por comandos.
- Deve deixar claro o carater educacional.
- Deve explicar tradeoffs tecnicos e limitacoes.
- Deve apontar onde cada requisito foi implementado ou planejado.
