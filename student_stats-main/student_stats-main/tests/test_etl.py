from app import etl


def test_resolve_source_uses_upload_or_sample(tmp_path, monkeypatch):
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    uploaded_file = uploads / "sources.txt"
    uploaded_file.write_text("name,inf_score,ma_score,history_score\n", encoding="utf-8")

    sample_file = tmp_path / "sample.txt"
    sample_file.write_text("name,inf_score,ma_score,history_score\n", encoding="utf-8")

    monkeypatch.setattr(etl, "UPLOAD_DIR", uploads)
    monkeypatch.setattr(etl, "SAMPLE_CSV", sample_file)

    assert etl.resolve_source("sources.txt") == uploaded_file
    assert etl.resolve_source("some_wrong.txt") == sample_file
