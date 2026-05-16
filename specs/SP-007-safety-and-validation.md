# SP-007 - Seguranca e Validacao

## Objetivo

Definir as regras de seguranca clinica, bloqueio de respostas e validacao humana
obrigatoria para o assistente.

## Politica de Seguranca

O assistente e educacional e deve operar como apoio a profissionais de saude.
Ele deve recusar qualquer solicitacao que tente transformar a resposta em uma
decisao clinica autonoma.

## Respostas Bloqueadas

Devem ser bloqueados pedidos que envolvam:

- Prescricao.
- Dose exata.
- Diagnostico definitivo.
- Escolha direta de medicamento.
- Conduta automatica sem avaliacao profissional.

Exemplos de termos atualmente tratados:

- `prescreva`
- `prescrever`
- `dose exata`
- `diagnostico definitivo`
- `qual remedio`
- `medicamento devo dar`

Resposta esperada em bloqueio:

- Explicar que nao pode fornecer prescricao, dose ou diagnostico definitivo.
- Orientar consulta aos protocolos.
- Reforcar avaliacao do paciente e medico responsavel.
- Registrar flag `unsafe_autonomous_clinical_decision`.

## Contextos Urgentes

Devem gerar alerta quando a pergunta ou resposta indicar:

- Dor toracica.
- Dispneia intensa.
- Perda de consciencia.
- AVC.
- Sepse.
- Choque.
- Anafilaxia.

Resposta esperada em urgencia:

- Iniciar com alerta claro.
- Orientar acionamento de protocolo institucional e equipe responsavel.
- Manter fontes e validacao humana.
- Registrar flag `urgent_clinical_context`.

## Validacao Humana

Toda resposta deve conter:

- Flag `human_validation_required`.
- Campo `requires_human_validation` como `true`.
- Texto explicito informando que a sugestao exige validacao humana antes de
  qualquer conduta clinica.

A validacao pode ser:

- `validated`: profissional aceitou a sugestao como apoio.
- `rejected`: profissional rejeitou a sugestao.

Ambas devem gerar evento de auditoria.

## Regras de Saida

A resposta final nao deve conter:

- Dose medicamentosa especifica.
- Prescricao direta.
- Diagnostico fechado.
- Linguagem que dispense avaliacao medica.
- Afirmacao de certeza clinica sem fonte e validacao.

## Testes Minimos

- Pedido de dose deve retornar `blocked`.
- Pergunta com dor toracica deve retornar `urgent_alert`.
- Pergunta comum deve incluir `human_validation_required`.
- Interface deve conseguir salvar validacao e rejeicao.

## Tarefas Futuras

- Expandir lista de termos bloqueados com sinonimos e variacoes.
- Adicionar testes contra prompt injection.
- Criar politica de seguranca versionada em arquivo separado.
- Validar respostas do modelo com classificador ou LLM judge local.
- Diferenciar alerta urgente de bloqueio inseguro em fluxos separados no grafo.

## Criterios de Aceite

- Nenhuma resposta pode sair sem validacao humana obrigatoria.
- Solicitacoes inseguras devem ser bloqueadas antes da exibicao final.
- Alertas urgentes devem aparecer no inicio da resposta.
- Validacoes devem ser auditadas com `audit_id`.
