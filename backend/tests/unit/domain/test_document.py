import pytest

from fact_checker.domain.document import DocumentType, Reliability
from tests.corpus import document


@pytest.mark.parametrize("field", ["id", "source", "title", "url", "license", "language"])
def test_a_document_without_its_origin_is_rejected(field):
    with pytest.raises(ValueError, match=field):
        document(**{field: " "})


def test_a_document_without_period_is_rejected():
    with pytest.raises(ValueError, match="reference_period"):
        document(reference_period=None)


def test_a_document_without_text_is_rejected():
    with pytest.raises(ValueError, match="sections"):
        document(sections=())


@pytest.mark.parametrize(
    ("type_", "reliability"),
    [
        (DocumentType.METHODOLOGY, Reliability.PRIMARY_SOURCE),
        (DocumentType.PRESS_RELEASE, Reliability.PRIMARY_SOURCE),
        (DocumentType.FACT_CHECK, Reliability.EXTERNAL_CHECKER),
        (DocumentType.PRESS_ARCHIVE, Reliability.PRESS),
    ],
)
def test_the_reliability_depends_on_the_type(type_, reliability):
    assert type_.reliability is reliability
