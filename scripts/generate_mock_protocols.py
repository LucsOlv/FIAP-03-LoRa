#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path


PROTOCOLS: list[dict[str, str]] = [
    {
        "slug": "dor_toracica",
        "title": "Protocolo Simulado de Dor Toracica",
        "summary": "Avaliar sinais vitais, caracteristicas da dor, fatores de risco cardiovascular e estabilidade hemodinamica.",
        "actions": "Realizar ECG em tempo oportuno, solicitar marcadores cardiacos conforme protocolo institucional e acionar equipe responsavel se houver criterios de gravidade.",
    },
    {
        "slug": "diabetes_infeccao",
        "title": "Protocolo Simulado de Diabetes e Infeccao",
        "summary": "Revisar glicemia capilar, sinais de infeccao, uso de insulina e fatores de descompensacao metabolica.",
        "actions": "Verificar hidratacao, exames laboratoriais pertinentes e orientar avaliacao medica presencial quando houver piora clinica.",
    },
    {
        "slug": "sepse",
        "title": "Protocolo Simulado de Sepse",
        "summary": "Identificar sinais de infeccao com disfuncao orgao-alvo, hipotensao, alteracao do estado mental e lactato elevado.",
        "actions": "Coletar exames, iniciar monitorizacao e acionar fluxos de atendimento rapido conforme gravidade.",
    },
    {
        "slug": "asthma_exacerbation",
        "title": "Protocolo Simulado de Exacerbacao de Asma",
        "summary": "Avaliar dispneia, sibilos, uso de musculatura acessoria, frequencia respiratoria e resposta a broncodilatador.",
        "actions": "Checar saturacao, revisar medicao em uso e encaminhar para assistencia imediata quando houver sinais de desconforto respiratorio importante.",
    },
    {
        "slug": "copd_exacerbation",
        "title": "Protocolo Simulado de Exacerbacao de DPOC",
        "summary": "Verificar padrao ventilatorio, cor da expectoracao, saturacao periferica e historia de tabagismo.",
        "actions": "Orientar avaliacao clinica, oxigenoterapia conforme indicacao institucional e monitorizacao de sinais de fadiga respiratoria.",
    },
    {
        "slug": "anaphylaxis",
        "title": "Protocolo Simulado de Anafilaxia",
        "summary": "Reconhecer urticaria, edema de vias aereas, broncoespasmo, hipotensao e exposicao recente a alergeno.",
        "actions": "Acionar atendimento urgente, monitorar vias aereas e seguir fluxo institucional de emergencias.",
    },
    {
        "slug": "stroke_ischemic",
        "title": "Protocolo Simulado de AVC Isquemico",
        "summary": "Investigar inicio dos sintomas, deficit focal, nivel de consciencia e ultima vez visto bem.",
        "actions": "Solicitar avaliacao neurológica urgente, imagem apropriada e manter tempo de atendimento documentado.",
    },
    {
        "slug": "stroke_hemorrhagic",
        "title": "Protocolo Simulado de AVC Hemorragico",
        "summary": "Avaliar cefaleia intensa, vomitos, rebaixamento de consciencia e hipertensao.",
        "actions": "Acionar suporte especializado, monitorar neurologia e evitar atrasos na estratificacao.",
    },
    {
        "slug": "hypoglycemia",
        "title": "Protocolo Simulado de Hipoglicemia",
        "summary": "Confirmar glicemia baixa, sintomas autonomicos, alteracao de comportamento e uso de hipoglicemiantes.",
        "actions": "Repetir glicemia, corrigir conforme fluxo local e reavaliar nivel de consciencia em seguida.",
    },
    {
        "slug": "hyperglycemia",
        "title": "Protocolo Simulado de Hiperglicemia",
        "summary": "Checar glicemia elevada, sede, poliuria, desidratacao e sinais de cetose.",
        "actions": "Solicitar exames complementares e orientar avaliacao presencial quando houver descompensacao metabolica.",
    },
    {
        "slug": "hypertensive_crisis",
        "title": "Protocolo Simulado de Crise Hipertensiva",
        "summary": "Revisar pressao arterial repetida, sintomas neurologicos, dor toracica e dispneia.",
        "actions": "Confirmar afericao, investigar lesao de orgao-alvo e acionar fluxo de urgencia se necessario.",
    },
    {
        "slug": "abdominal_pain",
        "title": "Protocolo Simulado de Dor Abdominal",
        "summary": "Caracterizar inicio, localizacao, irradiacao, febre, vomitos e sinais de irritacao peritoneal.",
        "actions": "Examinar sinais vitais, revisar exames disponiveis e orientar avaliacao presencial se houver alarme clinico.",
    },
    {
        "slug": "acute_diarrhea",
        "title": "Protocolo Simulado de Diarreia Aguda",
        "summary": "Avaliacao de numero de episodios, hidratacao, sangue nas fezes, febre e exposicao alimentar.",
        "actions": "Priorizar reposicao hidrica, estratificar gravidade e observar criterios para encaminhamento.",
    },
    {
        "slug": "vomiting",
        "title": "Protocolo Simulado de Vomitos Persistentes",
        "summary": "Verificar duracao, tolerancia oral, sinais de desidratacao e uso de medicamentos recentes.",
        "actions": "Reforcar monitorizacao, hidratar conforme indicacao e investigar sinais de obstrucao ou infeccao.",
    },
    {
        "slug": "fever",
        "title": "Protocolo Simulado de Febre",
        "summary": "Registrar temperatura, sintomas associados, duracao do quadro e antecedentes relevantes.",
        "actions": "Orientar pesquisa de foco, hidratar e revisar sinais de alarme antes de liberar conduta.",
    },
    {
        "slug": "syncope",
        "title": "Protocolo Simulado de Sincope",
        "summary": "Avaliar episodio testemunhado, trauma, palpitoes, dor toracica e recuperacao pos-evento.",
        "actions": "Solicitar avaliacao clinica, ECG e estratificacao de risco conforme contexto.",
    },
    {
        "slug": "chest_pain_low_risk",
        "title": "Protocolo Simulado de Dor Toracica de Baixo Risco",
        "summary": "Caracterizar dor, duracao, fatores desencadeantes e ausencias de sinais de gravidade.",
        "actions": "Rever exame fisico, ECG previo e orientar retorno se surgirem sinais de piora.",
    },
    {
        "slug": "allergic_rhinitis",
        "title": "Protocolo Simulado de Rinite Alérgica",
        "summary": "Considerar espirros, prurido nasal, rinorreia e exposicao ambiental.",
        "actions": "Orientar controle ambiental, revisar tratamento sintomatico e sinais de alarme respiratorio.",
    },
    {
        "slug": "sinusitis",
        "title": "Protocolo Simulado de Sinusite",
        "summary": "Observar dor facial, congestao, secrecao nasal e duracao dos sintomas.",
        "actions": "Diferenciar quadro viral de persistencia prolongada e encaminhar se houver complicacoes.",
    },
    {
        "slug": "otitis",
        "title": "Protocolo Simulado de Otalgia e Otite",
        "summary": "Investigar dor auricular, febre, secrecao e perda auditiva.",
        "actions": "Examinar conduto e orientar tratamento conforme faixa etaria e gravidade.",
    },
    {
        "slug": "pharyngitis",
        "title": "Protocolo Simulado de Faringite",
        "summary": "Analisar odinofagia, exsudato, febre, tosse e contato com casos semelhantes.",
        "actions": "Orientar avaliacao clinica e uso racional de testes conforme estratificacao local.",
    },
    {
        "slug": "influenza_like_illness",
        "title": "Protocolo Simulado de Sindrome Gripal",
        "summary": "Registrar febre, mialgia, tosse, dispneia e tempo de evolucao.",
        "actions": "Monitorar saturacao, orientar isolamento e reconhecer sinais de agravamento.",
    },
    {
        "slug": "pneumonia",
        "title": "Protocolo Simulado de Pneumonia Comunitaria",
        "summary": "Considerar febre, tosse, dispneia, dor pleuritica e achados de exame pulmonar.",
        "actions": "Solicitar imagem e estratificar gravidade conforme sinais vitais e funcao respiratoria.",
    },
    {
        "slug": "urinary_tract_infection",
        "title": "Protocolo Simulado de Infeccao Urinaria",
        "summary": "Verificar disuria, urgencia miccional, febre, dor lombar e gravidez.",
        "actions": "Orientar coleta de exames urinarios e diferenciar cistite de pielonefrite.",
    },
    {
        "slug": "pyelonephritis",
        "title": "Protocolo Simulado de Pielonefrite",
        "summary": "Investigar febre alta, dor em flanco, nauseas, vomitos e sinais sistêmicos.",
        "actions": "Priorizar avaliacao presencial, hidratacao e exames complementares.",
    },
    {
        "slug": "renal_colic",
        "title": "Protocolo Simulado de Colica Renal",
        "summary": "Caracterizar dor em flanco, irradiacao, hematúria e inquietacao.",
        "actions": "Apoiar analgesia conforme fluxo institucional e orientar rastreio de complicacoes.",
    },
    {
        "slug": "gastroenteritis",
        "title": "Protocolo Simulado de Gastroenterite",
        "summary": "Checar inicio agudo, diarreia, vomitos, febre e contato epidemiologico.",
        "actions": "Priorizar hidratacao oral, sinais de desidratacao e retorno para reevaluacao.",
    },
    {
        "slug": "constipation",
        "title": "Protocolo Simulado de Constipacao",
        "summary": "Registrar frequencia evacuatória, dor, uso de laxantes e sinais de obstrucao.",
        "actions": "Orientar medidas conservadoras e investigar alarmes quando o quadro for persistente.",
    },
    {
        "slug": "back_pain",
        "title": "Protocolo Simulado de Dor Lombar",
        "summary": "Identificar irradiacao, deficit neurologico, trauma, febre e perda ponderal.",
        "actions": "Distinguir quadro mecanico de sinais de alarme e encaminhar conforme gravidade.",
    },
    {
        "slug": "headache",
        "title": "Protocolo Simulado de Cefaleia",
        "summary": "Revisar padrao, inicio, aura, rigidez de nuca, febre e alteracoes neurologicas.",
        "actions": "Pesquisar sinais de alarme, revisar medicacoes e avaliar necessidade de imagem.",
    },
    {
        "slug": "migraine",
        "title": "Protocolo Simulado de Migranea",
        "summary": "Considerar cefaleia pulsátil, fotofobia, fonofobia, nauseas e recorrencia.",
        "actions": "Orientar controle de gatilhos e acompanhamento clinico quando houver refratariedade.",
    },
    {
        "slug": "conjunctivitis",
        "title": "Protocolo Simulado de Conjuntivite",
        "summary": "Examinar hiperemia ocular, secrecao, prurido e dor ocular.",
        "actions": "Diferenciar irritacao alergica de infeccao e orientar sinais de alarme visual.",
    },
    {
        "slug": "skin_infection",
        "title": "Protocolo Simulado de Infeccao de Pele e Partes Moles",
        "summary": "Avaliar eritema, calor local, dor, edema e progressao das lesoes.",
        "actions": "Registrar extensao, descartar abscesso e acompanhar resposta clinica.",
    },
    {
        "slug": "cellulitis",
        "title": "Protocolo Simulado de Celulite",
        "summary": "Observar area acometida, porta de entrada, febre e sinais sistemicos.",
        "actions": "Orientar inspeção seriada e encaminhar se houver expansao rapida ou dor intensa.",
    },
    {
        "slug": "abscess",
        "title": "Protocolo Simulado de Abscesso Cutaneo",
        "summary": "Identificar flutuacao, dor, drenagem e sinais de infeccao local.",
        "actions": "Checar necessidade de avaliacao procedural conforme fluxo institucional.",
    },
    {
        "slug": "burns",
        "title": "Protocolo Simulado de Queimaduras",
        "summary": "Calcular extensao, profundidade, localizacao, dor e exposicao a inalacao de fumaça.",
        "actions": "Priorizar resfriamento inicial, analgesia e referencia conforme area acometida.",
    },
    {
        "slug": "trauma_minor",
        "title": "Protocolo Simulado de Trauma Leve",
        "summary": "Registrar mecanica do trauma, dor, edema, mobilidade e perda de consciencia.",
        "actions": "Orientar exame fisico dirigido e uso de imagem apenas quando indicado.",
    },
    {
        "slug": "sprain",
        "title": "Protocolo Simulado de Entorse",
        "summary": "Avaliar deformidade, dor ao apoio, edema e estabilidade articular.",
        "actions": "Aplicar medidas iniciais e investigar fratura quando houver suspeita clinica.",
    },
    {
        "slug": "fracture_suspicion",
        "title": "Protocolo Simulado de Suspeita de Fratura",
        "summary": "Considerar dor localizada, deformidade, incapacidade funcional e trauma recente.",
        "actions": "Imobilizar conforme protocolo e encaminhar para avaliacao por imagem.",
    },
    {
        "slug": "seizure",
        "title": "Protocolo Simulado de Convulsao",
        "summary": "Registrar duracao, recuperacao pos-ictal, febre, trauma e historia previa.",
        "actions": "Monitorar via aerea, glicemia e necessidade de suporte imediato.",
    },
    {
        "slug": "status_epilepticus",
        "title": "Protocolo Simulado de Estado de Mal Epileptico",
        "summary": "Reconhecer crises prolongadas ou repetidas sem recuperacao adequada.",
        "actions": "Acionar resposta urgente e seguir fluxo institucional para estabilizacao.",
    },
    {
        "slug": "dehydration",
        "title": "Protocolo Simulado de Desidratacao",
        "summary": "Observar sede, mucosas secas, turgor reduzido, diurese e ortostatismo.",
        "actions": "Estratificar gravidade e indicar reidratacao conforme tolerancia.",
    },
    {
        "slug": "heat_illness",
        "title": "Protocolo Simulado de Doenca Relacionada ao Calor",
        "summary": "Checar exposicao, temperatura corporal, sudorese, confusao e fraqueza.",
        "actions": "Iniciar resfriamento, reposicao de liquidos e vigilância de sinais neurologicos.",
    },
    {
        "slug": "hypothermia",
        "title": "Protocolo Simulado de Hipotermia",
        "summary": "Identificar exposicao ao frio, tremores, bradicardia e rebaixamento do nivel de consciencia.",
        "actions": "Priorizar aquecimento e monitorizacao cardiaca conforme gravidade.",
    },
    {
        "slug": "pregnancy_bleeding",
        "title": "Protocolo Simulado de Sangramento na Gestacao",
        "summary": "Investigar idade gestacional, volume do sangramento, dor abdominal e estabilidade materna.",
        "actions": "Encaminhar para avaliacao obstetrica e monitorar sinais de choque.",
    },
    {
        "slug": "postpartum_bleeding",
        "title": "Protocolo Simulado de Sangramento Pos-Parto",
        "summary": "Verificar quantidade de sangramento, tonus uterino, pressao arterial e sintomas associados.",
        "actions": "Acionar equipe obstetrica e seguir fluxo de emergencias maternas.",
    },
    {
        "slug": "newborn_jaundice",
        "title": "Protocolo Simulado de Ictericia Neonatal",
        "summary": "Observar inicio precoce, intensidade da ictericia, alimentacao e perda ponderal.",
        "actions": "Solicitar avaliacao neonatal, bilirrubina quando indicada e seguimento curto.",
    },
    {
        "slug": "pediatric_fever",
        "title": "Protocolo Simulado de Febre na Pediatria",
        "summary": "Avaliar idade, estado geral, hidratacao, vacinas e sinais de gravidade.",
        "actions": "Estratificar risco, orientar pais e encaminhar se houver toxemia ou letargia.",
    },
    {
        "slug": "pediatric_bronchiolitis",
        "title": "Protocolo Simulado de Bronquiolite",
        "summary": "Checar saturacao, tiragem, alimentacao, idade e padrao respiratorio.",
        "actions": "Orientar suporte e reconhecer criterios para observacao hospitalar.",
    },
    {
        "slug": "geriatric_falls",
        "title": "Protocolo Simulado de Queda em Idoso",
        "summary": "Investigar trauma craniano, anticoagulacao, tontura, dor e perda funcional.",
        "actions": "Revisar risco de fratura, sangramento e necessidade de avaliacao presencial.",
    },
]


def render_protocol(item: dict[str, str]) -> str:
    subject = item["title"].replace("Protocolo Simulado de ", "").strip()
    lower_subject = subject.lower()
    indication = (
        f"Indicado quando houver suspeita clinica de {lower_subject}, "
        "necessidade de estratificacao inicial ou padronizacao do fluxo assistencial."
    )
    assessment = (
        "Na avaliacao inicial, confirmar sinais vitais, cronologia dos sintomas, "
        "antecedentes relevantes, medicações em uso, alergias e exame fisico dirigido."
    )
    treatment = (
        "A conduta deve priorizar medidas de suporte, tratamento sintomatico e "
        "correcao de fatores precipitantes conforme protocolo institucional, sem "
        "substituir avaliacao medica presencial."
    )
    monitoring = (
        "Solicitar exames complementares e monitorizacao conforme gravidade, com "
        "reavaliacao seriada para documentar resposta e detectar deterioracao."
    )
    red_flags = (
        "Sinais de alarme incluem instabilidade hemodinamica, alteracao do nivel "
        "de consciencia, desconforto respiratorio, dor refrataria, sangramento "
        "importante ou piora rapida do quadro."
    )
    follow_up = (
        "Antes da alta, revisar orientacoes de retorno, sinais de piora e necessidade "
        "de seguimento ambulatorial ou referencia para assistencia especializada."
    )

    return (
        f"# {item['title']}\n\n"
        f"{item['summary']}\n\n"
        "## Indicacoes\n\n"
        f"{indication}\n\n"
        "## Avaliacao inicial\n\n"
        f"{assessment}\n\n"
        "## Tratamento e conduta inicial\n\n"
        f"{treatment}\n\n"
        "## Exames e monitorizacao\n\n"
        f"{monitoring}\n\n"
        "## Sinais de alarme\n\n"
        f"{red_flags}\n\n"
        "## Seguimento\n\n"
        f"{follow_up}\n\n"
        f"{item['actions']}\n"
        "Este material e demonstrativo e nao substitui avaliacao medica.\n"
    )


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    output_dir = root / "data" / "protocols"
    output_dir.mkdir(parents=True, exist_ok=True)

    for item in PROTOCOLS:
        path = output_dir / f"{item['slug']}.md"
        path.write_text(render_protocol(item), encoding="utf-8")

    print(f"{len(PROTOCOLS)} protocolos gerados em {output_dir}")


if __name__ == "__main__":
    main()
