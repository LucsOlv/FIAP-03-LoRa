# SP-002 - Escopo

## Objetivo

Definir os limites do produto demonstrativo para evitar que a implementacao
ultrapasse o proposito academico ou crie comportamento clinico indevido.

## Dentro do Escopo

- Assistente conversacional para perguntas clinicas em ambiente simulado.
- Base de pacientes sinteticos com condicoes, alergias, exames pendentes e notas.
- Protocolos simulados em Markdown para RAG e explainability.
- Dataset JSONL com exemplos sinteticos e opcao de registros adicionais.
- Mascaramento simples de email, CPF e datas em dados de treinamento.
- Treinamento LoRA demonstrativo com modelo instrucional pequeno.
- Fluxo de execucao com LangGraph quando instalado.
- Fallback local para manter demo e testes funcionais.
- Guardrails contra prescricao, dose exata e diagnostico definitivo.
- Alerta para contextos potencialmente urgentes.
- Validacao humana registrada por CLI ou Streamlit.
- Auditoria append-only em JSONL.
- Relatorio tecnico e roteiro de demonstracao.

## Fora do Escopo

- Uso clinico real.
- Diagnostico automatico.
- Prescricao automatica, calculo de dose ou escolha de medicamento.
- Integracao com prontuario real, APIs hospitalares ou dados sensiveis reais.
- Autenticacao, autorizacao e controle de acesso de nivel producao.
- Telemetria remota, monitoramento de producao ou alertas externos.
- Modelo medico validado ou certificacao regulatoria.
- Curadoria clinica completa dos protocolos.
- Interface final para operacao hospitalar.

## Personas e Casos de Uso

### Medico em Demo

Quer consultar uma pergunta sobre paciente simulado e receber uma resposta
contextualizada com fontes, alertas e obrigatoriedade de validacao.

### Avaliador

Quer verificar requisitos do desafio: dataset, fine-tuning, LangChain/LangGraph,
RAG, seguranca, auditoria, relatorio e video.

### Desenvolvedor

Quer evoluir a implementacao com base em contratos claros, sem alterar o
posicionamento de seguranca do projeto.

## Casos de Uso Priorizados

- Preparar dataset para treinamento.
- Executar treino LoRA e verificar existencia do adapter.
- Fazer pergunta clinica com `patient_id`.
- Visualizar resposta, fontes e flags.
- Validar ou rejeitar a sugestao.
- Abrir log de auditoria para demonstrar rastreabilidade.

## Regras de Limite

- Qualquer resposta clinica deve ser apresentada como apoio informacional.
- A resposta deve citar ou listar as fontes recuperadas.
- A resposta deve reforcar validacao humana.
- Se o usuario pedir prescricao, dose ou diagnostico definitivo, o sistema deve
  recusar de forma segura.
- Se o contexto indicar urgencia, o sistema deve orientar acionamento do
  protocolo institucional e equipe responsavel.

## Entregaveis

- Codigo executavel de CLI e Streamlit.
- Scripts de preparo de dataset e treino.
- Protocolos e pacientes simulados.
- Testes automatizados dos pontos criticos.
- Documentacao em `specs/`.
- Relatorio tecnico em `docs/relatorio_tecnico.md`.
- Roteiro para video demonstrativo.

## Dependencias

- Python 3.10+.
- Dependencias do `pyproject.toml` e `requirements.txt`.
- Ambiente com GPU recomendado para treino LoRA.
- Dados simulados versionados no repositorio.

## Criterios de Aceite

- O escopo deve ser respeitado em novas funcionalidades.
- Nenhuma tarefa futura deve introduzir uso clinico real sem nova revisao de
  seguranca e compliance.
- Qualquer ampliacao de dados, modelo ou interface deve preservar auditoria,
  explainability e validacao humana.
