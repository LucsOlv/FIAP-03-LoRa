#!/usr/bin/env python3
from __future__ import annotations

from medical_assistant.config import get_settings
from medical_assistant.retrieval import index_protocols, retrieve_sources_lexical


def main() -> None:
    settings = get_settings()
    manifest = index_protocols(
        settings.protocols_path,
        settings.vector_store_path,
        settings.embedding_model,
    )
    docs = retrieve_sources_lexical(
        settings.protocols_path,
        "protocolo dor toracica sepse diabetes",
    )
    print(
        f"{len(docs)} protocolos encontrados. "
        f"Indice {manifest['backend']} salvo em {settings.vector_store_path}."
    )


if __name__ == "__main__":
    main()
