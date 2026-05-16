from medical_assistant.retrieval import VECTOR_STORE_MANIFEST, index_protocols, retrieve_sources


def test_retrieve_sources_scores_title_matches_first(tmp_path):
    protocols = tmp_path / "protocols"
    protocols.mkdir()
    (protocols / "dor_toracica.md").write_text(
        "# Protocolo de Dor Toracica\nRealizar ECG e avaliar sinais vitais.",
        encoding="utf-8",
    )
    (protocols / "sepse.md").write_text(
        "# Protocolo de Sepse\nAvaliar infeccao, hipotensao e lactato.",
        encoding="utf-8",
    )

    sources = retrieve_sources(protocols, "dor toracica e ECG")

    assert sources[0].title == "Dor Toracica"
    assert sources[0].rank == 1
    assert sources[0].score > 0


def test_index_protocols_writes_manifest_without_required_chroma(tmp_path):
    protocols = tmp_path / "protocols"
    vector_store = tmp_path / "vector"
    protocols.mkdir()
    (protocols / "sepse.md").write_text("# Sepse\nAvaliar protocolo.", encoding="utf-8")

    manifest = index_protocols(protocols, vector_store, "fake-embedding-model")

    assert manifest["document_count"] == 1
    assert manifest["embedding_model"] == "fake-embedding-model"
    assert (vector_store / VECTOR_STORE_MANIFEST).exists()
