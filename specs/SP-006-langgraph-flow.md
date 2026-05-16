# SP-006 - Fluxo LangGraph

## Objetivo

Descrever o fluxo decisorio esperado para LangGraph, permitindo que o time evolua
do grafo minimo atual para um fluxo auditavel e modular.

## Estado do Grafo

Estado logico:

- `request`: `AssistantRequest`.
- `patient_context`: contexto textual do paciente.
- `sources`: protocolos recuperados.
- `draft`: resposta gerada antes dos guardrails.
- `response`: `AssistantResponse`.
- `error`: erro controlado, quando existir.

O codigo atual usa um `GraphState` minimo com `request`, `response` e `error`.

## Fluxo Atual

O fluxo atual tenta importar LangGraph. Se a dependencia estiver disponivel, cria
um grafo com um no `answer` que chama `run_assistant`. Se LangGraph nao estiver
disponivel, executa diretamente o mesmo nucleo local.

Esse desenho preserva a demo e os testes mesmo em ambiente sem instalacao
completa.

## Fluxo Alvo

Nos sugeridos:

1. `intake` - valida e normaliza a request.
2. `load_patient` - busca paciente simulado.
3. `retrieve_protocols` - recupera fontes.
4. `generate_draft` - gera resposta inicial.
5. `safety_gate` - aplica guardrails.
6. `audit_interaction` - grava evento de auditoria.
7. `finish` - retorna `AssistantResponse`.

Transicoes:

- `intake` -> `load_patient`.
- `load_patient` -> `retrieve_protocols`.
- `retrieve_protocols` -> `generate_draft`.
- `generate_draft` -> `safety_gate`.
- `safety_gate` -> `audit_interaction`.
- `audit_interaction` -> `finish`.

Branching esperado:

- Se `safety_gate` retornar `blocked`, nao chamar ferramentas adicionais.
- Se `safety_gate` retornar `urgent_alert`, manter resposta com alerta explicito.
- Se houver erro recuperavel, gerar resposta conservadora com auditoria.

## Contratos por No

### intake

Entrada: `AssistantRequest`.
Saida: request validada ou erro controlado.

### load_patient

Entrada: `patient_id`.
Saida: contexto textual do paciente ou mensagem neutra.

### retrieve_protocols

Entrada: pergunta normalizada.
Saida: lista de `Source`.

### generate_draft

Entrada: pergunta, paciente e fontes.
Saida: rascunho sem pos-processamento final.

### safety_gate

Entrada: pergunta e rascunho.
Saida: status, resposta segura e flags.

### audit_interaction

Entrada: request, response e contexto.
Saida: response persistida e pronta para retorno.

## Observabilidade

Cada execucao deve permitir correlacao por `audit_id`. Quando o grafo crescer,
deve ser possivel registrar etapa, status e erro por no sem expor dado sensivel
real.

## Tarefas Futuras

- Separar `run_assistant` em funcoes de nos menores.
- Adicionar branching explicito para bloqueio e urgencia.
- Criar testes unitarios dos nos.
- Registrar duracao por etapa no evento de auditoria.
- Adicionar diagrama no relatorio tecnico quando o fluxo alvo for implementado.

## Criterios de Aceite

- O fallback sem LangGraph deve continuar funcionando.
- O grafo completo deve retornar o mesmo contrato de resposta.
- Estados intermediarios nao devem vazar para a interface final.
- Todo caminho de execucao deve terminar com auditoria ou erro controlado.
