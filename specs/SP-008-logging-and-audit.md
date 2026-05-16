# SP-008 - Logging e Auditoria

## Objetivo

Definir como registrar interacoes, respostas, fontes, flags e decisoes de
validacao para garantir rastreabilidade da demo.

## Arquivo de Auditoria

Caminho padrao:

```text
outputs/audit/interactions.jsonl
```

Configuravel por:

```text
AUDIT_LOG_PATH
```

Formato:

- JSONL.
- Um evento por linha.
- Append-only.
- Criado automaticamente se o diretorio nao existir.

## Tipos de Evento

### interaction

Gerado a cada consulta ao assistente.

Campos esperados:

- `type`: `interaction`.
- `request`: pergunta, paciente e medico solicitante.
- `response`: payload completo de resposta.
- `patient_context`: contexto textual usado.
- `prompt_hash`: valor correlacionado ao `audit_id`.

### validation

Gerado quando usuario valida ou rejeita uma sugestao.

Campos esperados:

- `type`: `validation`.
- `decision.audit_id`: id da interacao avaliada.
- `decision.decision`: `validated` ou `rejected`.
- `decision.reviewer_id`: usuario responsavel.
- `decision.reason`: motivo opcional.
- `decision.created_at`: data e hora da decisao.

## Identificador de Auditoria

O `audit_id` deve ser gerado por hash com:

- Timestamp UTC.
- `clinician_id`.
- Pergunta original.

O objetivo e correlacao demonstrativa, nao identificacao criptografica forte.

## Dados Permitidos

Como o projeto usa dados simulados, o log pode conter:

- Pergunta feita na demo.
- Identificador sintetico do paciente.
- Contexto sintetico.
- Fontes locais.
- Flags e status.

Nao deve conter dados reais de pacientes.

## Retencao e Privacidade

Para uso academico, os logs podem ser apagados entre demonstracoes. Se o projeto
for evoluido para ambiente real, sera necessario definir:

- Politica de retencao.
- Controle de acesso.
- Criptografia em repouso.
- Mascaramento de dados.
- Exportacao auditavel.
- Procedimento de exclusao.

## Observabilidade Futura

Quando o grafo for expandido, cada evento pode incluir:

- Duracao total.
- Duracao por no.
- Versao do prompt.
- Versao do modelo.
- Versao do adapter.
- Hash do dataset.
- Top-k de fontes recuperadas.

## Criterios de Aceite

- Toda consulta deve criar evento `interaction`.
- Toda validacao ou rejeicao deve criar evento `validation`.
- Eventos devem ser serializaveis em JSON.
- `audit_id` deve aparecer na resposta e no evento de validacao.
- A auditoria nao deve ser dependencia para resposta insegura: se falhar, o erro
  deve ser tratado de forma clara antes de uso real.
