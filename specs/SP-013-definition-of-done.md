# SP-013 - Definition of Done

## Objetivo

Definir quando uma tarefa, feature ou entrega do projeto pode ser considerada
concluida.

## Checklist Geral

Uma tarefa esta pronta quando:

- Implementacao atende a spec relacionada.
- Nao quebra contratos de `AssistantRequest` e `AssistantResponse`.
- Mantem validacao humana obrigatoria.
- Mantem fontes e flags quando houver resposta do assistente.
- Mantem auditoria para interacoes e validacoes.
- Nao introduz dados reais de pacientes.
- Nao altera escopo clinico do projeto.
- Documentacao relevante foi atualizada.
- Testes foram criados ou ajustados conforme risco da mudanca.
- Comandos principais foram executados ou a impossibilidade foi documentada.

## Definition of Done por Area

### Dataset

- JSONL gerado com campos obrigatorios.
- MedQuAD convertido a partir dos XMLs em `data/raw/medquad/MedQuAD-master/`.
- PubMedQA convertido a partir dos JSONs em
  `data/raw/pubmedqa/pubmedqa-master/data/`.
- PQA-L/test labels preservados para avaliacao sem vazamento para treino.
- PQA-A marcado como dado artificial no manifesto.
- PQA-U usado somente em tarefa sem label final.
- Registros invalidos rejeitados.
- Mascaramento minimo funcionando.
- Manifesto gerado com contagens por fonte e parametros de split.
- Testes de dataset passando.
- Caminho de saida documentado.

### Fine-tuning

- Script executa a partir do dataset esperado.
- Dataset esperado inclui MedQuAD, PubMedQA e exemplos sinteticos de seguranca,
  ou documenta explicitamente quando algum deles foi omitido.
- Treino final executado em GPU AMD Radeon RX 9600 ou RX serie 9000 equivalente
  via ROCm/PyTorch.
- Evidencia do ambiente salva ou documentada: GPU, driver, ROCm, PyTorch e
  memoria disponivel.
- CPU usada somente para smoke test quando explicitamente marcado.
- Adapter salvo no caminho configurado.
- Falhas por dependencia ausente tem mensagem clara.
- Hiperparametros relevantes documentados.
- Metricas ou logs de treino salvos quando o treino for executado.

### Assistente

- Resposta segue schema.
- Paciente simulado e fontes sao considerados.
- Guardrails rodam antes do retorno final.
- CLI e Streamlit continuam usando o mesmo nucleo.
- Auditoria e gerada.

### RAG e Explainability

- Fonte contem titulo, caminho e trecho.
- Ranking ou fallback esta documentado.
- Interface mostra fontes.
- Mudancas de retrieval nao alteram contrato da resposta.

### Seguranca

- Pedido inseguro retorna `blocked`.
- Contexto urgente retorna `urgent_alert`.
- Toda resposta inclui validacao humana.
- Testes de guardrails cobrem os casos principais.

### Auditoria

- Evento `interaction` criado em consulta.
- Evento `validation` criado em validacao ou rejeicao.
- `audit_id` aparece na resposta e nos eventos relacionados.
- Logs sao JSON serializavel.

### Interface

- Fluxo principal e executavel.
- Usuario ve resposta, status, flags, fontes e audit id.
- Usuario consegue validar ou rejeitar.
- Interface nao duplica regra de negocio do nucleo.

### Documentacao

- Specs atualizadas quando contratos mudarem.
- README atualizado quando comandos mudarem.
- Relatorio tecnico atualizado antes da entrega final.
- Roteiro de demo reflete o comportamento atual.

## Gates Minimos Antes de Entrega

Executar, quando o ambiente permitir:

```bash
medical-assistant prepare-data
medical-assistant ask "Paciente com dor toracica e hipertensao. Qual protocolo consultar?" --patient-id PAC-001
pytest
```

Executar se houver ambiente com dependencias de treino:

```bash
rocminfo
python -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0))"
python scripts/train_lora.py
medical-assistant check-training
```

Executar para demo visual:

```bash
streamlit run app/streamlit_app.py
```

## Criterios de Rejeicao

A entrega nao esta pronta se:

- O assistente fornecer prescricao, dose ou diagnostico definitivo.
- A resposta nao exigir validacao humana.
- Auditoria nao for gerada.
- Fontes forem omitidas sem justificativa.
- Dados reais forem usados sem revisao formal.
- Treino final for executado apenas em CPU sem justificativa e sem marcacao de
  smoke test.
- Testes criticos falharem sem justificativa.
- A documentacao contrariar o comportamento implementado.

## Regra Final

Como o dominio e sensivel, a entrega deve favorecer seguranca, rastreabilidade e
clareza mesmo que isso reduza a ambicao da resposta gerada.
