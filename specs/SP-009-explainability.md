# SP-009 - Explainability

## Objetivo

Definir como o assistente deve explicar de onde veio a resposta, quais fontes
foram consideradas e quais flags de seguranca influenciaram o resultado.

## Principios

- Toda resposta deve ser rastreavel para fontes locais.
- O usuario deve conseguir ver quais protocolos foram consultados.
- O sistema deve separar fonte recuperada de conclusao gerada.
- O status de seguranca deve ser explicito.
- A resposta deve ser compreensivel para avaliacao academica.

## Fontes

Cada fonte deve seguir o contrato `Source`:

- `title`: nome legivel do protocolo.
- `path`: caminho do arquivo local.
- `excerpt`: trecho usado como evidencia.

Fontes atuais:

- `data/protocols/dor_toracica.md`.
- `data/protocols/sepse.md`.
- `data/protocols/diabetes_infeccao.md`.

## Recuperacao Atual

A implementacao atual usa busca lexical simples:

- Extrai termos da pergunta.
- Pontua coincidencia no titulo.
- Pontua coincidencia no corpo.
- Da bonus quando a frase completa aparece no texto.
- Retorna ate `limit` fontes com score positivo.
- Usa um fallback demonstrativo com a primeira fonte quando nada pontua.

## Evolucao para RAG com Embeddings

Quando LangChain/Chroma forem integrados, o contrato de resposta nao deve mudar.
A mudanca deve ficar dentro da camada de recuperacao.

Requisitos futuros:

- Persistir embeddings em `outputs/vector_store`.
- Registrar modelo de embedding usado.
- Guardar score ou ranking da recuperacao.
- Permitir reindexacao dos protocolos.
- Testar relevancia minima por perguntas conhecidas.

## Explainability na Interface

CLI:

- Deve imprimir JSON com `sources`, `safety_flags` e `status`.

Streamlit:

- Deve exibir resposta.
- Deve exibir `Audit ID` e status.
- Deve listar flags.
- Deve listar fontes com titulo, caminho e trecho.

## Explainability na Resposta

A resposta textual deve:

- Indicar que se baseia em protocolos recuperados.
- Evitar afirmar que a fonte prova um diagnostico.
- Orientar revisao de sinais vitais, exames e criterios do protocolo.
- Reforcar validacao humana.

## Limites

Explainability nao significa explicacao clinica completa. Neste projeto, ela
significa rastrear quais documentos simulados influenciaram a resposta e quais
regras de seguranca foram aplicadas.

## Tarefas Futuras

- Incluir scores de relevancia nas fontes.
- Criar highlights do trecho usado.
- Adicionar testes de recuperacao por protocolo.
- Criar pagina no Streamlit para auditoria de fontes.
- Versionar protocolos para saber qual versao foi usada em cada resposta.

## Criterios de Aceite

- Toda resposta deve retornar pelo menos uma fonte ou explicitar ausencia.
- Fontes devem incluir caminho local e trecho.
- Flags de seguranca devem ser visiveis ao usuario.
- Auditoria deve registrar resposta e contexto usado.
