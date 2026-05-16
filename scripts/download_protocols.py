#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ProtocolSource:
    source_id: str
    title: str
    organization: str
    topic: str
    language: str
    country: str
    year: int | None
    url: str
    output_subdir: str
    filename: str
    document_type: str = "clinical_guideline"


DEFAULT_SOURCES: list[ProtocolSource] = [
    ProtocolSource(
        source_id="nice_ng19_diabetic_foot",
        title="NICE NG19 - Diabetic foot problems: prevention and management",
        organization="NICE",
        topic="diabetic_foot",
        language="en",
        country="UK",
        year=2015,
        url="https://www.nice.org.uk/guidance/ng19/resources/diabetic-foot-problems-prevention-and-management-pdf-1837279828933",
        output_subdir="nice/diabetic_foot",
        filename="nice_ng19_diabetic_foot_problems.pdf",
    ),
    ProtocolSource(
        source_id="nice_ng19_diabetic_foot_antimicrobial_visual_summary",
        title="NICE NG19 - Diabetic foot infection: antimicrobial prescribing visual summary",
        organization="NICE",
        topic="diabetic_foot_infection",
        language="en",
        country="UK",
        year=2024,
        url="https://www.nice.org.uk/guidance/ng19/resources/visual-summary-pdf-6954030109",
        output_subdir="nice/diabetic_foot",
        filename="nice_ng19_diabetic_foot_infection_antimicrobial_visual_summary.pdf",
    ),
    ProtocolSource(
        source_id="iwgdf_2023_infection_guideline",
        title="IWGDF/IDSA 2023 - Guidelines on diagnosis and treatment of diabetes-related foot infections",
        organization="IWGDF/IDSA",
        topic="diabetic_foot_infection",
        language="en",
        country="international",
        year=2023,
        url="https://iwgdfguidelines.org/wp-content/uploads/2023/07/IWGDF-2023-04-Infection-Guideline.pdf",
        output_subdir="iwgdf/diabetic_foot",
        filename="iwgdf_2023_infection_guideline.pdf",
    ),
    ProtocolSource(
        source_id="iwgdf_2023_practical_guidelines_pt",
        title="IWGDF 2023 - Diretrizes praticas sobre pe diabetico em portugues",
        organization="IWGDF",
        topic="diabetic_foot",
        language="pt",
        country="international",
        year=2023,
        url="https://www.saude.ba.gov.br/wp-content/uploads/2023/05/IWGDF-2023-TRADUZIDO-Practical-Guidelines-1-1_230516_145830.pdf",
        output_subdir="iwgdf/diabetic_foot",
        filename="iwgdf_2023_practical_guidelines_pt.pdf",
    ),
    ProtocolSource(
        source_id="ministerio_saude_pcdt_dm2_2026",
        title="PCDT Diabete Melito Tipo 2 - Ministerio da Saude / CONITEC",
        organization="Ministerio da Saude / CONITEC",
        topic="diabetes_type_2",
        language="pt",
        country="BR",
        year=2026,
        url="https://www.gov.br/conitec/pt-br/midias/protocolos/2026/pcdt-diabete-melito-tipo-2",
        output_subdir="ministerio-saude/diabetes",
        filename="pcdt_diabete_melito_tipo_2_2026.pdf",
    ),
    ProtocolSource(
        source_id="ministerio_saude_pcdt_dm2_2024",
        title="PCDT Diabetes Mellitus Tipo II - Ministerio da Saude",
        organization="Ministerio da Saude",
        topic="diabetes_type_2",
        language="pt",
        country="BR",
        year=2024,
        url="https://www.gov.br/conitec/pt-br/midias/protocolos/PCDTDM2.pdf",
        output_subdir="ministerio-saude/diabetes",
        filename="pcdt_diabetes_mellitus_tipo_2_2024.pdf",
    ),
    ProtocolSource(
        source_id="ministerio_saude_pcdt_dm1",
        title="PCDT Diabete Melito Tipo 1 - Ministerio da Saude",
        organization="Ministerio da Saude",
        topic="diabetes_type_1",
        language="pt",
        country="BR",
        year=None,
        url="https://bvsms.saude.gov.br/bvs/publicacoes/protocolo_clinico_terapeuticas_diabete_melito.pdf",
        output_subdir="ministerio-saude/diabetes",
        filename="pcdt_diabete_melito_tipo_1.pdf",
    ),
    ProtocolSource(
        source_id="who_pen_2020",
        title="WHO package of essential noncommunicable disease interventions for primary health care",
        organization="WHO",
        topic="primary_care_ncd_diabetes",
        language="en",
        country="international",
        year=2020,
        url="https://www.knowledge-action-portal.com/sites/default/files/2025-03/WHO%20PEN%20package%20of%20essential%20NCD%20interventions%202021.pdf",
        output_subdir="who/primary_care",
        filename="who_pen_primary_care_ncd_2020.pdf",
    ),
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, output_path: Path, timeout: int = 120, retries: int = 3) -> dict:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    headers = {
        "User-Agent": "Mozilla/5.0 medical-assistant-rag-downloader/1.0",
        "Accept": "application/pdf,text/html,application/xhtml+xml,*/*",
    }

    last_error: str | None = None

    for attempt in range(1, retries + 1):
        try:
            request = Request(url, headers=headers)
            with urlopen(request, timeout=timeout) as response:
                status = getattr(response, "status", 200)
                content_type = response.headers.get("Content-Type", "")
                final_url = response.geturl()
                data = response.read()

            if not data:
                raise RuntimeError("Resposta vazia")

            output_path.write_bytes(data)

            return {
                "ok": True,
                "status": status,
                "url": url,
                "final_url": final_url,
                "path": str(output_path),
                "bytes": len(data),
                "content_type": content_type,
                "sha256": sha256_file(output_path),
                "attempts": attempt,
                "error": None,
            }

        except HTTPError as exc:
            last_error = f"HTTP {exc.code}: {exc.reason}"
        except URLError as exc:
            last_error = f"URL error: {exc.reason}"
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"

        if attempt < retries:
            time.sleep(1.5 * attempt)

    return {
        "ok": False,
        "status": None,
        "url": url,
        "final_url": None,
        "path": str(output_path),
        "bytes": 0,
        "content_type": None,
        "sha256": None,
        "attempts": retries,
        "error": last_error,
    }


def iter_sources(selected_topics: set[str] | None = None) -> Iterable[ProtocolSource]:
    for source in DEFAULT_SOURCES:
        if selected_topics and source.topic not in selected_topics:
            continue
        yield source


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Baixa protocolos/diretrizes medicas publicas para usar no RAG."
    )
    parser.add_argument(
        "--output-dir",
        default="data/raw/protocols",
        help="Diretorio base onde os protocolos serao salvos.",
    )
    parser.add_argument(
        "--manifest",
        default=None,
        help="Caminho do manifest JSON. Padrao: <output-dir>/manifest.json",
    )
    parser.add_argument(
        "--topic",
        action="append",
        default=None,
        help=(
            "Filtra por topic. Pode repetir. Exemplos: diabetic_foot, "
            "diabetic_foot_infection, diabetes_type_2, primary_care_ncd_diabetes"
        ),
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Numero de tentativas por arquivo.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Timeout por download em segundos.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Nao baixa novamente arquivos que ja existem.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Lista fontes cadastradas e sai.",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    manifest_path = Path(args.manifest) if args.manifest else output_dir / "manifest.json"
    topics = set(args.topic) if args.topic else None

    sources = list(iter_sources(topics))

    if args.list:
        for source in sources:
            print(json.dumps(asdict(source), ensure_ascii=False))
        return

    results: list[dict] = []

    print(f"Fontes selecionadas: {len(sources)}")
    print(f"Output dir: {output_dir}")
    print(f"Manifest: {manifest_path}")

    for index, source in enumerate(sources, start=1):
        target = output_dir / source.output_subdir / source.filename

        print(f"\n[{index}/{len(sources)}] {source.source_id}")
        print(f"  {source.title}")
        print(f"  URL: {source.url}")
        print(f"  -> {target}")

        if args.skip_existing and target.exists():
            result = {
                "ok": True,
                "status": "skipped_existing",
                "url": source.url,
                "final_url": None,
                "path": str(target),
                "bytes": target.stat().st_size,
                "content_type": None,
                "sha256": sha256_file(target),
                "attempts": 0,
                "error": None,
            }
        else:
            result = download_file(
                source.url,
                target,
                timeout=args.timeout,
                retries=args.retries,
            )

        result["source"] = asdict(source)
        results.append(result)

        if result["ok"]:
            print(f"  OK: {result['bytes']} bytes sha256={result['sha256']}")
        else:
            print(f"  FALHOU: {result['error']}", file=sys.stderr)

    manifest_payload = {
        "created_at_epoch": int(time.time()),
        "output_dir": str(output_dir),
        "total": len(results),
        "ok": sum(1 for item in results if item["ok"]),
        "failed": sum(1 for item in results if not item["ok"]),
        "results": results,
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nResumo:")
    print(
        json.dumps(
            {key: manifest_payload[key] for key in ("total", "ok", "failed")},
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"Manifest salvo em: {manifest_path}")

    if manifest_payload["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
