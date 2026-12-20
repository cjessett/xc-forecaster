from urllib.error import HTTPError

import pytest

from xc.weather.coverage import probe


def test_metadata_then_real_chunk_path():
    urls = []

    def fetch(url):
        urls.append(url)
        return b'{"dtype":"<f2","chunks":[150,150]}' if len(urls) == 1 else b"abc"

    result = probe("2023010918", "TMP", fetch)
    assert result["status"] == "present"
    assert result["tile_bytes"] == 3
    assert urls[0].endswith("/prs/20230109/20230109_18z_anl.zarr/850mb/TMP/850mb/TMP/.zarray")
    assert urls[1] == result["url"] + "3.1"


@pytest.mark.parametrize("code,status", [(404, "missing"), (403, "request_failed"),
                                         (503, "request_failed")])
def test_metadata_does_not_prove_tile_exists(code, status):
    def fetch(url):
        if url.endswith(".zarray"):
            return b'{"dtype":"<f4","chunks":[150,150]}'
        raise HTTPError(url, code, "test", None, None)

    result = probe("2026120619", "HPBL", fetch)
    assert (result["stage"], result["status"]) == ("tile", status)


def test_bad_metadata_and_timeout():
    def timeout(url):
        raise TimeoutError

    assert probe("2026120619", "HPBL", timeout)["status"] == "request_failed"
    assert probe("2026120619", "HPBL", lambda url: b"bad")["status"] == "invalid_metadata"
