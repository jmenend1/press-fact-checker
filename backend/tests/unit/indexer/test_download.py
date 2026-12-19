from datetime import UTC, datetime

from fact_checker.adapters.corpus_files import CorpusFiles
from fact_checker.application.ports import SourceUnavailable
from fact_checker.indexer.download import download
from tests.unit.adapters.test_official_pages import ARTICLE, page, press


class FixedClock:
    def now(self):
        return datetime(2026, 12, 19, tzinfo=UTC)


class Web:
    def __init__(self, answers):
        self.answers = answers

    def get(self, url):
        answer = self.answers[url]
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_a_failed_page_does_not_stop_the_rest_nor_delete_its_copy(tmp_path):
    files = CorpusFiles(tmp_path)
    good, broken, changed = (page(id=f"ine-epa-{n}", url=f"https://ine/{n}") for n in "abc")
    web = {good.url: press(ARTICLE), broken.url: press(ARTICLE), changed.url: press(ARTICLE)}
    assert download((good, broken, changed), Web(web), FixedClock(), files).failures == {}

    web |= {
        good.url: press(ARTICLE.replace("158.600", "158.700")),
        broken.url: SourceUnavailable("www.ine.es no responde"),
        changed.url: b"<html>Otra cosa</html>",
    }
    result = download((good, broken, changed), Web(web), FixedClock(), files)
    assert result.updated == ("ine-epa-a",)
    assert result.failures.keys() == {"ine-epa-b", "ine-epa-c"}
    assert len(files.load((good, broken, changed))) == 3
