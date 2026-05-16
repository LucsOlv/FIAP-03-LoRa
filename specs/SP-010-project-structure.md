# SP-010 - Estrutura do Projeto

## Objetivo

Definir a organizacao do repositorio para orientar manutencao, novas tarefas e
separacao entre codigo, dados, documentacao e artefatos gerados.

## Estrutura Atual

```text
.
+-- app/
|   +-- streamlit_app.py
+-- data/
|   +-- protocols/
|   +-- raw/
|   +-- structured/
+-- docs/
|   +-- relatorio_tecnico.md
+-- scripts/
|   +-- bootstrap_demo.py
|   +-- ingest_protocols.py
|   +-- train_lora.py
+-- specs/
|   +-- SP-xxx-*.md
+-- src/
|   +-- medical_assistant/
+-- tests/
+-- outputs/
+-- spec.txt
+-- README.md
+-- pyproject.toml
+-- requirements.txt
```

## Responsabilidades por Diretorio

### `src/medical_assistant/`

Nucleo da aplicacao. Deve conter regras de dominio, orquestracao, schemas,
retrieval, guardrails, auditoria, configuracao e CLI.

### `app/`

Interfaces de usuario. Atualmente contem a demo Streamlit. Deve consumir o
nucleo da aplicacao, sem duplicar regra de negocio.

### `scripts/`

Automacoes executaveis para preparo de demo, indexacao e treinamento. Scripts
podem depender do pacote em `src`, mas nao devem conter regra de produto que
precise ser reutilizada por CLI e Streamlit.

### `data/`

Dados versionados e simulados:

- `protocols/`: protocolos em Markdown usados pelo RAG.
- `raw/`: datasets externos baixados para curadoria e conversao.
- `structured/`: pacientes sinteticos e registros estruturados.

Dados reais de pacientes nao devem ser adicionados aqui. Datasets externos
baixados em `raw/` devem ter origem, licenca, citacao e validacao registradas em
`data/raw/README.md` e no manifesto gerado pelo pipeline.

### `outputs/`

Artefatos gerados em execucao:

- Auditoria.
- Vector store demonstrativo.
- Metricas de treinamento.
- Outros outputs locais.

Esses arquivos sao derivados e podem ser limpos entre execucoes.

### `docs/`

Documentos finais de entrega, como relatorio tecnico.

### `specs/`

Documentacao de desenvolvimento orientada a spec-driven design. Deve ser usada
pelos devs para planejar, implementar e validar funcionalidades.

### `.agents/`

Diretorio reservado para metadados ou automacoes de agentes. No estado atual, o
projeto nao define arquivos dentro dele. Por isso, a documentacao funcional deve
continuar em `specs/` ate existir uma convencao explicita.

## Convencoes

- Criar novas specs como `SP-014-nome-da-area.md`.
- Manter nomes de arquivos em minusculo e com hifen.
- Usar portugues nos documentos do projeto.
- Manter conteudo clinico como demonstrativo e simulado.
- Nao misturar docs de implementacao com artefatos gerados.
- Nao versionar modelos grandes, adapters treinados pesados ou bases reais.
- Se o repositorio for publicado, avaliar ignorar ou armazenar fora do Git os
  arquivos grandes em `data/raw/`.

## Modulos Principais

- `assistant.py`: orquestra request, fontes, guardrails e auditoria.
- `graph.py`: integra LangGraph com fallback local.
- `retrieval.py`: recupera protocolos.
- `guardrails.py`: aplica politicas de seguranca.
- `dataset.py`: prepara dataset JSONL.
- `validation.py`: salva validacao humana.
- `audit.py`: grava eventos JSONL.
- `schemas.py`: contratos de request, response, source, patient e validation.
- `config.py`: caminhos e variaveis de ambiente.
- `cli.py`: comandos Typer.

## Criterios de Aceite

- Novas funcionalidades devem respeitar as responsabilidades dos diretorios.
- Documentacao de desenvolvimento deve ficar em `specs/`.
- Relatorio final deve ficar em `docs/`.
- Dados reais nao devem ser adicionados ao repositorio.
- Interfaces devem reutilizar o nucleo em `src/medical_assistant`.
