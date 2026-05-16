# SP-001 - Visao Geral do Projeto

## Status

Draft para desenvolvimento e validacao academica.

## Objetivo

Construir um assistente medico demonstrativo para a FIAP Fase 3 que apoie
profissionais de saude na consulta de protocolos, interpretacao de contexto
clinico simulado e geracao de sugestoes de proximos passos com validacao humana
obrigatoria.

O sistema nao deve diagnosticar, prescrever, definir doses ou substituir decisao
clinica. Toda resposta deve deixar claro que a conduta final depende do medico
responsavel.

## Problema

Profissionais de saude frequentemente precisam consultar protocolos, dados de
prontuario e exames pendentes antes de tomar uma decisao. O projeto demonstra
como IA generativa pode organizar esse contexto e sugerir uma linha de raciocinio
auditavel, mantendo barreiras de seguranca e rastreabilidade.

## Usuarios

- Medico ou profissional de saude em ambiente demonstrativo.
- Avaliador academico que precisa verificar arquitetura, execucao e seguranca.
- Desenvolvedor que ira evoluir o fluxo, o RAG, o fine-tuning e a interface.

## Capacidades Principais

- Preparar dataset JSONL para fine-tuning.
- Treinar adapter LoRA sobre modelo instrucional.
- Consultar protocolos simulados em `data/protocols`.
- Carregar pacientes simulados de `data/structured/patients.json`.
- Executar perguntas via CLI e Streamlit.
- Aplicar guardrails para bloquear pedidos inseguros.
- Registrar interacoes e validacoes em auditoria JSONL.
- Expor fontes usadas na resposta para explainability.

## Arquitetura em Alto Nivel

1. Entrada pelo CLI (`medical-assistant ask`) ou Streamlit.
2. Criacao de `AssistantRequest` com pergunta, paciente e medico solicitante.
3. Execucao pelo fluxo LangGraph quando disponivel, com fallback local.
4. Recuperacao de contexto do paciente simulado.
5. Recuperacao de protocolos relevantes.
6. Geracao de rascunho da resposta com base no contexto.
7. Aplicacao de guardrails e classificacao de status.
8. Persistencia de auditoria com `audit_id`, fontes, flags e resposta.
9. Validacao ou rejeicao manual pelo profissional.

## Principios de Design

- Seguranca clinica acima de completude da resposta.
- Rastreabilidade em todas as interacoes relevantes.
- Demonstracao funcional mesmo sem dependencias pesadas instaladas.
- Separacao clara entre dado simulado, log gerado, codigo e documentacao.
- Evolucao incremental: a busca lexical atual pode ser substituida por embeddings
  sem mudar o contrato de resposta.

## Componentes Relacionados

- `src/medical_assistant/assistant.py` - orquestracao da resposta.
- `src/medical_assistant/graph.py` - fluxo LangGraph e fallback.
- `src/medical_assistant/retrieval.py` - recuperacao de protocolos.
- `src/medical_assistant/guardrails.py` - regras de seguranca.
- `src/medical_assistant/audit.py` - persistencia de auditoria.
- `app/streamlit_app.py` - interface demonstrativa.
- `scripts/train_lora.py` - treinamento LoRA.

## Criterios de Aceite

- O projeto deve executar uma consulta demonstrativa usando paciente simulado.
- A resposta deve conter fontes e flags de seguranca.
- Toda resposta deve exigir validacao humana.
- Pedidos de prescricao, dose exata ou diagnostico definitivo devem ser bloqueados.
- Interacoes e validacoes devem ser registradas em log de auditoria.
- A documentacao deve permitir que outro dev entenda o fluxo sem ler todo o codigo.

## Fora do Uso Pretendido

Este projeto e apenas educacional. Nao deve ser usado em atendimento real,
triagem real, integracao hospitalar real ou tomada de decisao clinica.
