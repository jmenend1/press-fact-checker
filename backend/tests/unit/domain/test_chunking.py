from hypothesis import given
from hypothesis import strategies as st

from fact_checker.domain.chunking import MAX_CHARACTERS, chunk
from fact_checker.domain.document import Block, BlockKind, Section
from tests.corpus import document, paragraph

SENTENCE = "La tasa de paro es el cociente entre los parados y los activos. "


def chunks_of(*blocks, title="Conceptos"):
    return chunk(document(sections=(Section(title, blocks),)))


def test_short_paragraphs_of_a_section_stay_together():
    (passage,) = chunks_of(paragraph("Uno."), paragraph("Dos."))
    assert passage.text == "Uno.\nDos."


def test_sections_are_not_mixed():
    sections = (Section("A", (paragraph("Uno."),)), Section("B", (paragraph("Dos."),)))
    assert [(p.section, p.text) for p in chunk(document(sections=sections))] == [
        ("A", "Uno."),
        ("B", "Dos."),
    ]


def test_every_chunk_keeps_the_titles_and_the_origin():
    (passage,) = chunks_of(paragraph("Uno."))
    assert passage.document.title == "Encuesta de Población Activa (EPA)"
    assert passage.section == "Conceptos"


def test_a_table_or_a_definition_is_never_split():
    for kind in (BlockKind.TABLE, BlockKind.DEFINITION):
        long = Block(kind, SENTENCE.strip() * 60)
        passages = chunks_of(paragraph("Antes."), long, paragraph("Después."))
        assert [p.text for p in passages] == ["Antes.", long.text, "Después."]


def test_a_long_paragraph_is_split_between_sentences():
    passages = chunks_of(paragraph((SENTENCE * 60).strip()))
    assert len(passages) > 1
    assert all(len(p.text) <= MAX_CHARACTERS and p.text.endswith(".") for p in passages)


def test_the_context_is_the_neighbour_of_the_same_section():
    definitions = [Block(BlockKind.DEFINITION, text) for text in ("Uno.", "Dos.", "Tres.")]
    first, second, third = chunks_of(*definitions)
    assert (first.before, first.after) == ("", "Dos.")
    assert (second.before, second.after) == ("Uno.", "Tres.")
    assert (third.before, third.after) == ("Dos.", "")


def test_the_same_content_always_gets_the_same_identifier():
    assert chunks_of(paragraph("Uno."))[0].id == chunks_of(paragraph("Uno."))[0].id


def test_a_different_word_changes_the_fingerprint():
    one, other = (chunks_of(paragraph(t))[0] for t in ("El paro bajó.", "El paro subió."))
    assert one.fingerprint != other.fingerprint
    assert one.id != other.id


def test_a_new_section_does_not_change_the_other_identifiers():
    old = Section("A", (paragraph("Uno."),))
    new = Section("Nueva", (paragraph("Cero."),))
    before = chunk(document(sections=(old,)))
    after = chunk(document(sections=(new, old)))
    assert after[1].id == before[0].id


def test_the_same_text_in_two_documents_gets_two_identifiers():
    one = chunk(document(id="ine-epa-3t2024"))[0]
    assert one.id != chunk(document())[0].id


def test_repeated_text_in_a_section_is_kept_once():
    repeated = Block(BlockKind.DEFINITION, "Uno.")
    assert len(chunks_of(repeated, repeated)) == 1


@given(st.lists(st.text("ab. ", min_size=1, max_size=3000).filter(str.strip), min_size=1))
def test_no_word_is_lost(texts):
    words = [w for t in texts for w in t.split()]
    passages = chunks_of(*(paragraph(t) for t in texts))
    # Los fragmentos repetidos se guardan una vez
    assert set(words) == {w for p in passages for w in p.text.split()}
