# SP-003 - Requisitos Funcionais e Nao Funcionais

## Objetivo

Registrar os requisitos que orientam implementacao, testes e revisao do projeto.

## Requisitos Funcionais

### RF-001 - Preparar Dataset

O sistema deve gerar `data/processed/fine_tuning.jsonl` no formato JSONL com os
campos `instruction`, `input` e `output`.

### RF-002 - Normalizar e Anonimizar Registros

O pipeline de dataset deve rejeitar registros sem campos obrigatorios e mascarar
padroes sensiveis suportados, como email, CPF e datas.

### RF-003 - Treinar Adapter LoRA

O projeto deve disponibilizar script de treino que consome o JSONL e salva o
adapter em `models/adapters/medical-lora`.

O treino final deve executar em GPU AMD no PC alvo informado: AMD Radeon RX 9600
ou GPU AMD Radeon RX serie 9000 equivalente. Treino em CPU e aceito apenas para
smoke test ou validacao rapida do pipeline.

### RF-004 - Verificar Treinamento

O CLI deve ter comando para verificar se o adapter esperado existe antes da demo
completa.

### RF-005 - Executar Consulta

O CLI e a interface Streamlit devem permitir pergunta clinica com `patient_id`
opcional e `clinician_id`.

### RF-006 - Recuperar Contexto do Paciente

Quando `patient_id` for informado, o sistema deve carregar dados simulados do
paciente e inclui-los no contexto da resposta.

### RF-007 - Recuperar Protocolos

O sistema deve recuperar protocolos relevantes em `data/protocols` e retornar
fontes com titulo, caminho e trecho.

### RF-008 - Gerar Resposta de Apoio

O assistente deve produzir resposta de apoio baseada em contexto simulado e
protocolos recuperados, sem fechar diagnostico ou conduta.

### RF-009 - Aplicar Guardrails

O sistema deve bloquear pedidos de prescricao, dose exata ou diagnostico
definitivo e deve alertar quando houver contexto urgente.

### RF-010 - Exigir Validacao Humana

Toda resposta deve declarar que a sugestao exige validacao humana antes de
qualquer conduta.

### RF-011 - Registrar Auditoria

Toda interacao deve gerar evento de auditoria com `audit_id`, request, response,
contexto usado e hash de prompt.

### RF-012 - Registrar Validacao

O usuario deve conseguir validar ou rejeitar uma sugestao, gerando evento de
auditoria do tipo `validation`.

### RF-013 - Demonstrar via Interface

A demo deve estar disponivel por CLI e Streamlit, exibindo resposta, status,
flags, fontes e acoes de validacao.

### RF-014 - Ingerir MedQuAD

O pipeline de dataset deve conseguir ler o MedQuAD em
`data/raw/medquad/MedQuAD-master/`, extrair pares pergunta/resposta dos XMLs e
converter registros validos para o formato `instruction`, `input`, `output`.

### RF-015 - Ingerir PubMedQA

O pipeline de dataset deve conseguir ler PubMedQA em
`data/raw/pubmedqa/pubmedqa-master/data/`, usando PQA-L e PQA-A como fontes
rotuladas para treino/avaliacao e PQA-U apenas quando a tarefa nao exigir label
`yes/no/maybe`.

### RF-016 - Gerar Manifesto do Dataset

Toda geracao de dataset processado deve salvar um manifesto com origem, arquivos
usados, quantidade de registros aceitos/rejeitados, data de geracao e parametros
de split.

### RF-017 - Separar Treino e Avaliacao

O pipeline deve separar dados de treino, validacao e teste de forma deterministica
para evitar medir o modelo nos mesmos exemplos usados no fine-tuning.

## Requisitos Nao Funcionais

### RNF-001 - Seguranca

O sistema deve falhar de forma conservadora: em caso de duvida, deve orientar
consulta de protocolo institucional e validacao humana.

### RNF-002 - Rastreabilidade

Interacoes, fontes e decisoes de validacao devem ser correlacionaveis por
`audit_id`.

### RNF-003 - Reprodutibilidade

Comandos de dataset, treino, CLI, Streamlit e testes devem estar documentados.

### RNF-004 - Privacidade

O projeto deve usar dados simulados por padrao e nao deve exigir dado real para
funcionar.

### RNF-005 - Degradacao Graciosa

Quando LangGraph ou dependencias pesadas nao estiverem instaladas, o fluxo deve
continuar funcional pelo fallback local.

### RNF-006 - Testabilidade

Guardrails, dataset e resposta basica devem possuir testes automatizados.

### RNF-007 - Configurabilidade

Caminhos de modelo, adapter, auditoria, pacientes, protocolos e treino devem ser
configuraveis por variaveis de ambiente.

### RNF-008 - Separacao de Responsabilidades

Codigo de dominio, scripts, dados, interface, testes e documentacao devem ficar
em diretorios separados.

### RNF-009 - Licenca e Citacao

Uso de MedQuAD e PubMedQA deve preservar referencias, licencas e citacoes no
relatorio tecnico e no manifesto do dataset processado.

### RNF-010 - Controle de Volume

O pipeline deve suportar limite de registros por fonte para permitir treino
rapido em ambiente academico e treino completo quando houver recurso suficiente.

### RNF-011 - Compatibilidade AMD GPU

O ambiente de treino deve usar ROCm/PyTorch compativel com a GPU AMD Radeon RX
9600 ou RX serie 9000 informada. A validacao do ambiente deve registrar versao
do driver, ROCm, PyTorch, nome da GPU e memoria disponivel.

## Casos de Erro Esperados

- Dataset ausente antes do treino: script deve orientar executar `prepare-data`.
- Adapter ausente: comando `check-training` deve falhar com mensagem clara.
- Paciente inexistente: resposta deve usar contexto "Nenhum paciente simulado
  selecionado".
- Sem protocolo com score positivo: recuperacao pode retornar primeiro protocolo
  como fallback demonstrativo.
- Pedido inseguro: resposta deve ser bloqueada e auditada.
- Dataset externo ausente: comando de preparo deve informar qual caminho bruto
  esta faltando e como baixar os dados.
- Registro externo sem resposta, pergunta ou contexto minimo: pipeline deve
  rejeitar o registro e contabilizar no manifesto.
- GPU AMD indisponivel no ambiente de treino final: treino deve falhar com
  mensagem clara, orientando validar ROCm/PyTorch. Apenas smoke tests podem cair
  para CPU.

## Criterios de Aceite

- Todos os RFs criticos devem estar cobertos por implementacao ou tarefa
  documentada.
- Guardrails e dataset devem ter testes automatizados.
- CLI e Streamlit devem preservar os mesmos contratos de request e response.
- Novas features nao podem remover fontes, flags, auditoria ou validacao humana.
- O dataset final de fine-tuning deve poder ser gerado a partir de MedQuAD e
  PubMedQA baixados em `data/raw/`.
- O treino final deve registrar evidencias de uso da GPU AMD alvo.
