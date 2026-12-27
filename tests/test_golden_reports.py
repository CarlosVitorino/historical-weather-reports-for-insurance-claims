"""Report bytes are fixed: the same snapshot gives exactly these PDFs, in both markets.

These hashes guard refactors: moving code between modules must not change a single byte of a report a buyer already
holds. When a report's content or layout changes on purpose, bump that market's RENDER_VERSION and update the hash
here in the same commit.
"""
import hashlib

import pytest

from test_fixture_report import ADDR as US_ADDR, DAY as US_DAY, FIXTURES as US_FIXTURES
from test_fr_report import ADDRESS as FR_ADDR, DAY as FR_DAY, make_snapshot, no_map_tiles  # noqa: F401 (fixture)
from wxreport.markets.fr import report as fr_report
from wxreport.markets.us import report as us_report

US_GOLDEN = {
    "property": "eb0cab9b547bc80c98e477b0d537152259d1a6e906f04def59e923744d06310f",
}
FR_GOLDEN = {
    "fr-tempete": "ca296fd2d139091940f2a667ae6611b8201a433ec080b52b717eba9b3b367f9a",
    "fr-grele": "c5e9aab670ba070fe5b15431619bc2c742c98ffba60e9d1195e383206a50c224",
    "fr-eau": "53e350a0d0e9472ebee5928fb7b1e1a4e1ee3c15cee86b3f716ab1a6af494a53",
    "fr-gel": "02afd3ac72fd587c8ccebaed96bf333ec9d033568428a56d9ed234aff59d0788",
    "fr-route": "fff1a98aeb612d7485cf4f7e27aaa62a6000a89a07cce1aa9997db92addbe8ea",
    "fr-autre": "e452365d8cbcd7412b73e7d4f9a955932235dc41140ba170db4e15f29225e6b3",
}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@pytest.mark.parametrize("report_type", sorted(US_GOLDEN))
def test_us_report_bytes(report_type):
    ctx = us_report.gather(US_ADDR, US_DAY, root=US_FIXTURES, offline=True, report_type=report_type)
    assert sha(us_report.build_pdf(ctx)) == US_GOLDEN[report_type]


@pytest.mark.parametrize("report_type", sorted(FR_GOLDEN))
def test_fr_report_bytes(report_type, tmp_path):
    request = {"address": FR_ADDR, "date": FR_DAY, "lat": None, "lon": None, "report_type": report_type,
               "event_time": None}
    make_snapshot(tmp_path, request)
    ctx = fr_report.gather(FR_ADDR, FR_DAY, root=tmp_path, report_type=report_type)
    assert sha(fr_report.build_pdf(ctx)) == FR_GOLDEN[report_type]
