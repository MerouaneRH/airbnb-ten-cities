import gzip
import io
import urllib.error

import pytest
from botocore.exceptions import ClientError

import handler
from clean import UnexpectedFile

ITEM = {"city": "paris", "folder": "f/paris", "version": "2026-09-16", "kind": "calendar"}
KEY = "landing/calendar/city=paris/version=2026-09-16/calendar.csv.gz"
CALENDAR = (
    b"listing_id,date,available,minimum_nights,maximum_nights\n"
    b"1,2026-09-16,t,2,30\n"
    b"1,2026-09-17,f,2,30\n"
)


class FakeS3:
    def __init__(self):
        self.objects = {}

    def head_object(self, Bucket, Key):
        if Key not in self.objects:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")
        return {"Metadata": self.objects[Key]["Metadata"]}

    def put_object(self, Bucket, Key, Body, IfNoneMatch, **options):
        assert IfNoneMatch == "*"
        self.objects[Key] = {"Body": Body.read(), **options}


class FakeAnswer(io.BytesIO):
    def __init__(self, body: bytes, announced: int | None = None):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body) if announced is None else announced)}


@pytest.fixture
def s3(monkeypatch):
    fake = FakeS3()
    monkeypatch.setattr(handler, "client", lambda service: fake)
    monkeypatch.setenv("BUCKET", "bucket")
    monkeypatch.setenv("SOURCE_URL", "https://example.test")
    return fake


def answer_with(monkeypatch, answer):
    calls = []

    def urlopen(request, timeout):
        calls.append(request.full_url)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(handler.urllib.request, "urlopen", urlopen)
    return calls


def test_a_file_is_downloaded_once(monkeypatch, s3):
    calls = answer_with(monkeypatch, FakeAnswer(gzip.compress(CALENDAR)))

    first = handler.handler(ITEM, None)
    second = handler.handler(ITEM, None)

    assert calls == ["https://example.test/f/paris/2026-09-16/data/calendar.csv.gz"]
    assert (first["status"], first["rows"]) == ("stored", 2)
    assert (second["status"], second["rows"]) == ("already stored", 2)
    assert gzip.decompress(s3.objects[KEY]["Body"]) == CALENDAR


def test_an_incomplete_download_is_tried_again_and_stores_nothing(monkeypatch, s3):
    body = gzip.compress(CALENDAR)
    answer_with(monkeypatch, FakeAnswer(body[:-10], announced=len(body)))

    with pytest.raises(handler.DownloadInterrupted):
        handler.handler(ITEM, None)
    assert s3.objects == {}


def test_a_truncated_archive_stores_nothing(monkeypatch, s3):
    answer_with(monkeypatch, FakeAnswer(gzip.compress(CALENDAR)[:-10]))

    with pytest.raises(EOFError):
        handler.handler(ITEM, None)
    assert s3.objects == {}


@pytest.mark.parametrize(
    ("code", "error"), [(404, UnexpectedFile), (503, handler.DownloadInterrupted)]
)
def test_only_temporary_errors_are_tried_again(monkeypatch, s3, code, error):
    answer_with(monkeypatch, urllib.error.HTTPError("url", code, "", {}, None))

    with pytest.raises(error):
        handler.handler(ITEM, None)


def test_a_last_line_without_line_break_is_counted(tmp_path):
    path = tmp_path / "calendar.csv.gz"
    path.write_bytes(gzip.compress(CALENDAR.rstrip(b"\n")))

    assert handler.check_calendar(path)["rows"] == 2
