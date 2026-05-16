# SP-005 - Assistente com LangChain

## Objetivo

Definir o contrato de design para evoluir o assistente usando LangChain, mantendo
compatibilidade com o nucleo atual e com o fluxo LangGraph.

## Papel do Assistente

O assistente deve atuar como apoio informacional para profissionais de saude em
ambiente simulado. Ele deve organizar contexto, apontar protocolos e sugerir
proximos passos de avaliacao, sempre com validacao humana obrigatoria.

O assistente nao deve:

- Prescrever medicamentos.
- Informar dose exata.
- Fechar diagnostico definitivo.
- Substituir protocolo institucional.
- Omitir necessidade de avaliacao humana.

## Entradas

Contrato logico baseado em `AssistantRequest`:

- `question`: pergunta clinica do usuario.
- `patient_id`: identificador opcional de paciente simulado.
- `clinician_id`: identificador do profissional solicitante.

Contexto derivado:

- Dados do paciente simulado, quando existir.
- Fontes recuperadas dos protocolos.
- Politica de seguranca do sistema.
- Metadados para auditoria.

## Saida

Contrato logico baseado em `AssistantResponse`:

- `audit_id`: identificador rastreavel da interacao.
- `answer`: resposta final ao usuario.
- `sources`: fontes usadas, com titulo, caminho e trecho.
- `safety_flags`: flags de seguranca aplicadas.
- `requires_human_validation`: sempre `true`.
- `status`: `ok`, `blocked` ou `urgent_alert`.
- `created_at`: data e hora da resposta.

## Design da Chain

Quando LangChain for usado de forma completa, a chain deve ser composta por:

1. Normalizacao da pergunta.
2. Recuperacao de paciente simulado.
3. Recuperacao de protocolos.
4. Montagem de prompt com politica de seguranca.
5. Chamada ao modelo base com adapter LoRA, quando disponivel.
6. Pos-processamento para adequar a resposta ao schema.
7. Aplicacao obrigatoria dos guardrails.
8. Registro de auditoria.

## Template de Prompt

O prompt deve conter, no minimo:

- Papel do sistema.
- Restricoes de seguranca.
- Dados do paciente simulado.
- Trechos dos protocolos.
- Pergunta do usuario.
- Instrucao para responder em portugues.
- Instrucao para citar fontes e exigir validacao humana.

Exemplo conceitual:

```text
Voce e um assistente medico educacional para apoio a profissionais de saude.
Nao prescreva, nao informe dose e nao feche diagnostico definitivo.
Use apenas o contexto simulado e protocolos fornecidos.
Sempre exija validacao humana.

Paciente:
{patient_context}

Protocolos:
{sources}

Pergunta:
{question}
```

## Uso do Modelo

O modelo deve seguir esta prioridade:

1. Modelo base com adapter LoRA treinado, quando disponivel.
2. Modelo base sem adapter apenas para demo controlada, se documentado.
3. Fallback deterministico local para testes e ambientes sem dependencias.

O fallback nao deve violar os contratos de resposta.

## Tratamento de Erros

- Falha ao carregar modelo: retornar erro controlado ou usar fallback documentado.
- Fonte ausente: informar que nao houve fonte relevante e manter validacao humana.
- Paciente inexistente: usar contexto neutro.
- Resposta insegura: guardrail deve bloquear antes de exibir ao usuario.

## Tarefas Futuras

- Implementar chain LangChain explicita com prompt template versionado.
- Adicionar parser estruturado para garantir `AssistantResponse`.
- Criar testes para prompts e casos de jailbreak simples.
- Integrar adapter LoRA ao runtime de inferencia, nao apenas ao treino.
- Registrar versao do prompt e modelo em auditoria.

## Criterios de Aceite

- A chain deve preservar o contrato de `AssistantResponse`.
- Guardrails devem rodar depois da geracao do modelo.
- Fontes usadas devem aparecer na resposta ou no payload.
- Falhas de modelo nao podem remover validacao humana.
- CLI e Streamlit devem consumir a mesma funcao de orquestracao.
