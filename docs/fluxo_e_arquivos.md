# Fluxo atual e arquivos principais

Este documento descreve como o sistema esta funcionando agora, considerando a
interface Streamlit atual, o fluxo de decisao, o carregamento opcional do modelo
LoRA, RAG, guardrails, validacao humana e auditoria.

> Uso exclusivamente academico/demonstrativo. O sistema nao deve ser usado para
> diagnostico, prescricao ou decisao clinica real.

## Visao geral

O projeto e um assistente medico educacional com:

- Interface Streamlit em duas telas: `Atendimento` e `Verificacao`.
- Chat simples para o medico conversar com o assistente.
- Selecao de paciente simulado.
- Opcao de carregar o modelo LoRA em memoria e manter carregado enquanto o app
  estiver aberto.
- Recuperacao de protocolos simulados por RAG.
- Geracao de resposta por modelo LoRA ou por resposta deterministica local.
- Guardrails para bloquear respostas inseguras.
- Validacao humana obrigatoria.
- Auditoria em JSONL para interacoes e decisoes de validacao.

## Fluxo da interface Streamlit

Arquivo principal: `app/streamlit_app.py`.

### 1. Inicializacao

Ao abrir o app com:

```bash
streamlit run app/streamlit_app.py
```

o Streamlit:

1. Carrega configuracoes via `get_settings()`.
2. Carrega pacientes simulados de `data/structured/patients.json`.
3. Le eventos recentes de auditoria em `outputs/audit/interactions.jsonl`.
4. Calcula metricas operacionais.
5. Inicializa estados de tela em `st.session_state`, principalmente:
   - `chat_messages`: historico do chat da sessao atual.
   - `use_model_generation`: indica se a geracao por modelo deve ser usada.
   - `last_response`: ultima resposta completa do fluxo.
   - `last_latency`: tempo da ultima consulta.

### 2. Sidebar

A lateral do sistema tem quatro grupos.

#### Console

Permite alternar a tela:

- `Atendimento`: tela limpa para uso pelo medico.
- `Verificacao`: tela tecnica para auditoria, fontes, metricas e detalhes.

#### Contexto

Campos:

- `Paciente simulado`: escolhe um ID de paciente carregado de
  `data/structured/patients.json`.
- `Medico responsavel`: define o `clinician_id` gravado no request e na
  auditoria.

#### Motor IA

Mostra o modo atual e permite controlar o modelo:

- `Carregar modelo`: chama `preload_model()`, que carrega o pipeline LoRA em
  memoria.
- `Desligar`: chama `unload_model()`, limpa o cache do modelo e tenta liberar
  memoria.

Quando o modelo e carregado, ele permanece em memoria enquanto o processo do
Streamlit continuar vivo ou ate o usuario clicar em `Desligar`.

Se o modelo nao estiver carregado ou se `use_model_generation` estiver desligado,
o sistema usa resposta deterministica local.

#### Governanca

Mostra que a validacao humana e obrigatoria e informa o caminho do arquivo de
auditoria.

### 3. Tela Atendimento

Esta tela e a experiencia principal do medico.

Ela mostra:

1. Painel `Chat clinico`.
2. Botao `Limpar chat`.
3. Historico simples do chat:
   - `Medico: ...`
   - `Assistente (status): ...`
4. Campo de mensagem.
5. Botao `Enviar`.
6. Resumo do paciente selecionado.
7. Painel `Decisao humana` apos a primeira resposta.

Quando o medico envia uma mensagem:

1. A mensagem entra em `st.session_state["chat_messages"]`.
2. O app monta um `AssistantRequest` com:
   - `question`: texto digitado.
   - `patient_id`: paciente selecionado, se houver.
   - `clinician_id`: medico responsavel.
3. O app chama `run_decision_flow(request, runtime_settings)`.
4. A resposta retornada e salva em:
   - `st.session_state["last_response"]`.
   - `st.session_state["last_latency"]`.
   - `st.session_state["chat_messages"]`, como mensagem do assistente.
5. A tela recarrega para exibir a nova conversa.

### 4. Validacao humana

Apos uma resposta, aparecem os botoes:

- `Validar resposta`
- `Rejeitar resposta`

Esses botoes chamam `submit_validation()`, que cria um `ValidationDecision` e
salva o evento via `save_validation()`.

O evento de validacao fica no mesmo arquivo de auditoria das interacoes:

```text
outputs/audit/interactions.jsonl
```

### 5. Tela Verificacao

Esta tela separa os detalhes tecnicos da tela do medico.

Ela mostra:

- Metricas operacionais:
  - consultas
  - validacao
  - alertas
  - bloqueios
  - pacientes
  - protocolos
- Resumo da ultima consulta.
- Status da resposta.
- Quantidade de fontes.
- Latencia.
- Exigencia de validacao.
- `audit_id`.
- Flags de seguranca.
- Fluxo executado (`graph_steps`).
- Resposta bruta do modelo.
- Protocolos recuperados.
- Atividade recente da auditoria.
- Grafico de distribuicao operacional.
- Total de validacoes e rejeicoes.

Se nenhuma consulta foi feita ainda na sessao, a tela informa que e necessario
executar uma consulta no `Atendimento`.

## Fluxo interno de decisao

Arquivo principal: `src/medical_assistant/graph.py`.

A chamada principal e:

```python
run_decision_flow(request, settings)
```

O fluxo tenta usar LangGraph. Se LangGraph nao estiver disponivel, usa um fluxo
local equivalente em `_run_local_flow()`.

### Etapas executadas

1. `intake`
   - Valida se a pergunta nao esta vazia.
   - Cria o `audit_id` com `make_audit_id()`.

2. `load_patient`
   - Carrega contexto do paciente usando `_patient_context()`.
   - Se nenhum paciente foi selecionado, usa texto padrao indicando ausencia de
     paciente simulado.

3. `retrieve_protocols`
   - Chama `retrieve_sources()`.
   - Busca protocolos em `data/protocols`.
   - Define `sources` e `source_excerpt`.

4. `generate_draft`
   - Se `settings.enable_model_generation=True`, tenta gerar com LoRA via
     `generate_model_draft()`.
   - Se o modelo falhar, registra erro e segue para fluxo de erro seguro.
   - Se o modelo estiver desabilitado, usa `_generate_draft()` deterministico.

5. `safety_gate`
   - Chama `enforce_safe_answer()`.
   - Define:
     - `status`
     - `answer`
     - `flags`

6. Roteamento de seguranca
   - `blocked`: conteudo inseguro bloqueado.
   - `urgent_alert`: alerta urgente.
   - `ok`: apoio liberado.

7. `audit_interaction`
   - Cria `AssistantResponse`.
   - Grava evento `interaction` no arquivo de auditoria.

8. `finish`
   - Finaliza a resposta e preserva `graph_steps`.

## Geracao de resposta

Existem dois caminhos.

### Caminho 1: modelo LoRA

Arquivo: `src/medical_assistant/model.py`.

Funcoes importantes:

- `_load_generator(model_base, adapter_path)`
  - Carrega tokenizer, modelo base e adapter LoRA.
  - Usa `@lru_cache(maxsize=1)`, entao o modelo fica em memoria no processo.

- `preload_generator(settings)`
  - Forca o carregamento antes da primeira pergunta.
  - E acionado pelo botao `Carregar modelo`.

- `is_generator_loaded()`
  - Informa se o cache ja tem modelo carregado.

- `unload_generator()`
  - Limpa o cache e tenta liberar memoria.
  - E acionado pelo botao `Desligar`.

- `generate_model_draft(settings, question, patient_context, source_excerpt)`
  - Monta o prompt.
  - Chama o pipeline de geracao.
  - Retorna o texto bruto do modelo.

Observacao: o modelo permanece carregado somente enquanto o processo do
Streamlit existir. Se o app for encerrado, a memoria e liberada pelo proprio
processo.

### Caminho 2: resposta deterministica

Arquivo: `src/medical_assistant/assistant.py`.

Funcao:

- `_generate_draft(question, patient_context, source_excerpt)`

Esse caminho gera uma resposta simples com base no contexto do paciente e no
trecho do protocolo recuperado. Ele e usado quando o modelo LoRA nao esta
habilitado/carregado.

## RAG e protocolos

Arquivo principal: `src/medical_assistant/retrieval.py`.

Responsabilidades:

- Ler arquivos `.md` em `data/protocols`.
- Tentar recuperar fontes por indice vetorial Chroma em
  `outputs/vector_store`.
- Usar fallback lexical se Chroma/embeddings nao estiverem disponiveis.
- Retornar lista de `Source` com:
  - `title`
  - `path`
  - `excerpt`
  - `score`
  - `rank`

Script relacionado:

- `scripts/ingest_protocols.py`
  - Indexa protocolos.
  - Cria manifesto em `outputs/vector_store/protocol_index_manifest.json`.

## Guardrails

Arquivo: `src/medical_assistant/guardrails.py`.

Responsabilidades:

- Bloquear pedidos de prescricao, dose exata, diagnostico definitivo ou decisao
  clinica autonoma.
- Marcar alertas urgentes.
- Acrescentar aviso de validacao humana obrigatoria.
- Retornar:
  - `status`
  - `answer`
  - `flags`

Status esperados:

- `ok`: apoio liberado.
- `blocked`: resposta bloqueada por risco.
- `urgent_alert`: caso com alerta urgente.

## Auditoria e validacao

Arquivos:

- `src/medical_assistant/audit.py`
- `src/medical_assistant/validation.py`
- `outputs/audit/interactions.jsonl`

### Auditoria de interacao

Cada chamada ao assistente grava um evento `interaction` contendo:

- request original.
- resposta final.
- contexto do paciente.
- fontes recuperadas.
- flags de seguranca.
- etapas do grafo.
- `audit_id`.
- erro, se houver.

### Auditoria de validacao

Cada clique em `Validar resposta` ou `Rejeitar resposta` grava um evento
`validation` contendo:

- `audit_id`.
- decisao (`validated` ou `rejected`).
- revisor.
- motivo, se houver.
- data/hora.

## Schemas principais

Arquivo: `src/medical_assistant/schemas.py`.

Principais classes:

- `Patient`
  - Representa paciente simulado.

- `AssistantRequest`
  - Entrada do fluxo.
  - Campos: `question`, `patient_id`, `clinician_id`.

- `AssistantResponse`
  - Saida do fluxo.
  - Campos: `audit_id`, `answer`, `raw_response`, `sources`,
    `safety_flags`, `graph_steps`, `status`.

- `Source`
  - Fonte recuperada pelo RAG.

- `ValidationDecision`
  - Decisao humana registrada apos resposta.

## Arquivos mais importantes

### Interface

- `app/streamlit_app.py`
  - Interface principal.
  - Sidebar.
  - Tela `Atendimento`.
  - Tela `Verificacao`.
  - Chat simples.
  - Controle de carregar/desligar modelo.
  - Validacao humana.
  - Renderizacao de metricas, fontes, paciente e auditoria.

### Nucleo do fluxo

- `src/medical_assistant/graph.py`
  - Orquestra o fluxo de decisao.
  - Usa LangGraph quando disponivel.
  - Tem fallback local equivalente.

- `src/medical_assistant/assistant.py`
  - Gera contexto do paciente.
  - Implementa resposta deterministica local.
  - Tambem contem `run_assistant()`, usado por caminhos mais simples/legados.

- `src/medical_assistant/model.py`
  - Carrega modelo base e adapter LoRA.
  - Mantem modelo em memoria com `lru_cache`.
  - Gera resposta por modelo quando habilitado.

- `src/medical_assistant/retrieval.py`
  - Recupera protocolos.
  - Usa Chroma quando disponivel.
  - Usa fallback lexical se necessario.

- `src/medical_assistant/guardrails.py`
  - Aplica regras de seguranca.
  - Bloqueia pedidos inadequados.
  - Marca alertas e flags.

### Dados, configuracao e persistencia

- `src/medical_assistant/config.py`
  - Le `.env`.
  - Centraliza caminhos e flags do sistema.

- `src/medical_assistant/schemas.py`
  - Define estruturas de request, response, paciente, fonte e validacao.

- `src/medical_assistant/patients.py`
  - Carrega pacientes simulados.

- `src/medical_assistant/audit.py`
  - Cria `audit_id`.
  - Grava e lista eventos JSONL.

- `src/medical_assistant/validation.py`
  - Salva decisoes humanas.

### CLI

- `src/medical_assistant/cli.py`
  - Comandos de terminal.
  - Permite executar consulta, preparar dados, listar auditoria e checar treino.

### Scripts

- `scripts/ingest_protocols.py`
  - Indexa protocolos para RAG.

- `scripts/train_lora.py`
  - Treina adapter LoRA.

- `scripts/capture_training_env.py`
  - Captura evidencias do ambiente de treino.

- `scripts/build_medical_training_jsonl.py`
  - Gera dataset processado.

### Dados

- `data/protocols/`
  - Protocolos simulados em Markdown usados pelo RAG.

- `data/structured/patients.json`
  - Pacientes simulados usados no contexto.

- `models/adapters/medical-lora/`
  - Adapter LoRA esperado para geracao por modelo.

- `outputs/vector_store/`
  - Indice vetorial e manifesto de indexacao.

- `outputs/audit/interactions.jsonl`
  - Log de interacoes e validacoes.

### Testes

- `tests/test_graph.py`
  - Testa fluxo LangGraph/fallback.

- `tests/test_guardrails.py`
  - Testa bloqueios e alertas.

- `tests/test_retrieval.py`
  - Testa recuperacao de protocolos.

- `tests/test_audit.py`
  - Testa auditoria.

- `tests/test_model.py`
  - Testa integracao/fallback de modelo.

- `tests/test_dataset.py`
  - Testa dataset e processamento.

## Resumo do caminho de uma pergunta

```text
Medico digita mensagem no Atendimento
        |
        v
app/streamlit_app.py cria AssistantRequest
        |
        v
graph.run_decision_flow()
        |
        v
intake -> load_patient -> retrieve_protocols -> generate_draft
        |
        v
model.py gera com LoRA OU assistant.py gera resposta deterministica
        |
        v
guardrails.enforce_safe_answer()
        |
        v
audit_interaction grava JSONL
        |
        v
Streamlit mostra resposta no chat
        |
        v
Medico valida ou rejeita
        |
        v
validation.py grava evento validation no JSONL
```

