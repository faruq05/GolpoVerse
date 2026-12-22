import hashlib

from app.speech.model_files import matches, sha256_of


def test_checksum_matches_only_the_same_bytes(tmp_path):
    path = tmp_path / "model.bin"
    path.write_bytes(b"speech")
    expected = hashlib.sha256(b"speech").hexdigest()
    assert sha256_of(path) == expected
    assert matches(path, expected)
    assert not matches(path, "0" * 64)


def test_a_changed_file_is_checked_again(tmp_path):
    path = tmp_path / "model.bin"
    path.write_bytes(b"speech")
    good = hashlib.sha256(b"speech").hexdigest()
    assert matches(path, good)
    path.write_bytes(b"damaged!")
    assert not matches(path, good)


def test_adapter_reports_a_damaged_decoder(tmp_path):
    import asyncio

    from app.speech.adapters.svara import SvaraAdapter

    decoder = tmp_path / "decoder.onnx"
    decoder.write_bytes(b"not the real decoder")
    adapter = SvaraAdapter(None, "voice", decoder)
    problem = asyncio.run(adapter.problem())
    assert problem and "damaged" in problem
