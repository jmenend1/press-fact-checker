"""Convierte las páginas del INE y Eurostat en documentos de texto. No guarda HTML."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime

from bs4 import BeautifulSoup
from bs4.element import NavigableString, PageElement, Tag

from fact_checker.adapters.corpus_manifest import ApprovedPage, PageFormat
from fact_checker.domain.document import Block, BlockKind, Document, Section, Suspicion
from fact_checker.domain.periods import parse_period
from fact_checker.domain.untrusted_text import clean, contains_orders


class InvalidPage(Exception):
    """La página no es la esperada. Si ha cambiado de formato, hay que revisarla a mano."""


ROOTS = {
    PageFormat.INE_PRESS: "main",
    PageFormat.INE_REPORT: "ul.secciones",
    PageFormat.INE_FAQ: "#cuerpo ul.secciones",
    PageFormat.EUROSTAT_METADATA: "#detailContentDisseminated",
    PageFormat.EUROSTAT_GLOSSARY: ".mw-parser-output",
}
# Los gráficos repiten cifras que ya da la API oficial
_IGNORED_TAGS = {"script", "style", "textarea", "svg", "noscript", "template", "iframe", "img"}
_INLINE_TAGS = {"a", "abbr", "b", "em", "i", "small", "span", "strong", "sub", "sup", "u", "font"}
_HIDDEN_STYLE = re.compile(
    r"display:none|visibility:hidden|font-size:0(?![.\d])|opacity:0(?![.\d])", re.IGNORECASE
)
# Repetidos en cada nota, o listas de enlaces
_REPEATED_TITLES = re.compile(
    r"^(más información|revisiones y actualizaci[oó]n|novedades en la próxima"
    r"|related |statistical data|further information|see also|annexes|footnotes)",
    re.IGNORECASE,
)
_METHOD_NOTE = re.compile(r"^nota metodológica", re.IGNORECASE)
# Apartados del informe europeo ESMS que explican qué mide el indicador y con qué límites
_USEFUL_CHAPTERS = {3, 4, 5, 12, 13, 15, 17, 18}
_CLASSIFICATIONS = "3.2."
_CHAPTER = re.compile(r"^(\d+)\.(?:\d+\.)* ")
_LAST_POSTED = "2.2."
_EMPTY = re.compile(
    r"^(not applicable|not available|no aplica\w*|no procede|-)?\.?$", re.IGNORECASE
)

_MONTHS = {
    name: number
    for names in (
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
        "january february march april may june july august september october november december",
    )
    for number, name in enumerate(names.split(), 1)
}
_DATE = re.compile(r"(\d{1,2})(?: de |/| )(\w+)(?: de |/| )(\d{4})")


def _parse_date(text: str) -> date | None:
    match = _DATE.search(text.lower())
    if match is None:
        return None
    month = _MONTHS.get(match[2]) or (int(match[2]) if match[2].isdigit() else 0)
    try:
        return date(int(match[3]), month, int(match[1]))
    except ValueError:
        return None


@dataclass
class _Reader:
    """Recorre la página en orden: un título abre sección y lo demás es texto."""

    page: ApprovedPage
    title: str
    sections: list[tuple[str, list[Block]]] = field(default_factory=list)
    published_at: date | None = None
    hidden_text: bool = False
    _heading: str = field(init=False)
    _root: Tag | None = None
    _term: str = ""
    _definition: list[str] = field(default_factory=list)
    _inline: str = ""

    def __post_init__(self) -> None:
        self._heading = self.title

    def read(self, root: Tag) -> None:
        # Eurostat sirve su raíz oculta y la muestra con JavaScript
        self._root = root
        self._visit_tag(root)
        self._end_definition()

    def _clean(self, text: str) -> str:
        visible, had_hidden = clean(text)
        self.hidden_text |= had_hidden
        return visible

    def _visit(self, node: Tag) -> None:
        for child in node.children:
            if type(child) is NavigableString:
                self._inline += child
            elif isinstance(child, Tag):
                self._visit_tag(child)

    def _visit_tag(self, tag: Tag) -> None:
        if tag.name in _IGNORED_TAGS or "grafico" in tag.get_attribute_list("class"):
            return
        if _is_hidden(tag) and tag is not self._root:
            self.hidden_text |= bool(tag.get_text(strip=True))
        elif (heading := self._heading_of(tag)) is not None:
            self._end_text()
            self._open(heading)
        elif tag.name == "table":
            self._end_text()
            self._add(Block(BlockKind.TABLE, "\n".join(self._rows(tag))))
        elif tag.name in _INLINE_TAGS:
            self._visit(tag)
        else:
            self._end_text()
            if tag.name == "article":
                self._open(self.title)
            self._visit(tag)
            self._end_text()

    def _heading_of(self, tag: Tag) -> str | None:
        is_heading = tag.name in {"h2", "h3"} or (
            self.page.format in (PageFormat.INE_REPORT, PageFormat.INE_FAQ)
            and "title" in tag.get_attribute_list("class")
        )
        if not is_heading:
            return None
        for ignored in tag.find_all(list(_IGNORED_TAGS)):
            ignored.decompose()
        return self._clean(tag.get_text(" "))

    def _rows(self, table: Tag) -> Iterator[str]:
        for row in table.find_all("tr"):
            cells = [self._clean(cell.get_text(" ")) for cell in row.find_all(["th", "td"])]
            if any(cells):
                yield " | ".join(cells)

    def _open(self, heading: str) -> None:
        self._end_definition()
        if self.page.format is PageFormat.INE_REPORT and not _CHAPTER.match(heading):
            # Un término dentro de su apartado
            self._term = heading
        else:
            self._heading = heading

    def _end_text(self) -> None:
        text = self._clean(self._inline)
        self._inline = ""
        if _EMPTY.match(text):
            return
        if self._heading.startswith(_LAST_POSTED):
            self.published_at = self.published_at or _parse_date(text)
        if self._term:
            self._definition.append(text)
        else:
            self._add(Block(BlockKind.PARAGRAPH, text))

    def _end_definition(self) -> None:
        if self._definition:
            text = f"{self._term}: {' '.join(self._definition)}"
            self._add(Block(BlockKind.DEFINITION, text))
        self._term, self._definition = "", []

    def _is_useful(self, heading: str) -> bool:
        if _METHOD_NOTE.match(heading):
            return self.page.keep_method_note
        if self.page.format in (PageFormat.INE_REPORT, PageFormat.EUROSTAT_METADATA):
            chapter = _CHAPTER.match(heading)
            return (
                chapter is not None
                and int(chapter[1]) in _USEFUL_CHAPTERS
                and not heading.startswith(_CLASSIFICATIONS)
            )
        return not _REPEATED_TITLES.match(heading)

    def _add(self, block: Block) -> None:
        if not block.text or not self._is_useful(self._heading):
            return
        if not self.sections or self.sections[-1][0] != self._heading:
            self.sections.append((self._heading, []))
        self.sections[-1][1].append(block)


def _is_hidden(tag: Tag) -> bool:
    style = re.sub(r"\s", "", str(tag.get("style", "")))
    return tag.has_attr("hidden") or _HIDDEN_STYLE.search(style) is not None


def _text(page: PageElement | None) -> str:
    return clean(page.get_text(" "))[0] if page else ""


def _check_period(page: ApprovedPage, text: str) -> None:
    """La página tiene que hablar del periodo que dice la lista."""
    # «Cuarto trimestre 2024», y en la población «1 de enero de 2025»
    found = parse_period(re.sub(r"(?<!de) (\d{4})\b", r" de \1", text), None)
    expected = page.reference_period
    if found is None or found.period is None:
        raise InvalidPage(f"{page.id}: no se entiende el periodo «{text}»")
    if found.period.start > expected.end or found.period.end < expected.start:
        raise InvalidPage(f"{page.id}: el periodo no es el esperado, sino «{text}»")


def read_page(page: ApprovedPage, content: bytes, retrieved_at: datetime) -> Document:
    if b"<" not in content[:1000] or b"\0" in content:
        raise InvalidPage(f"{page.id}: no es una página web")
    soup = BeautifulSoup(content, "html.parser", from_encoding="utf-8")
    root = soup.select_one(ROOTS[page.format])
    if root is None:
        raise InvalidPage(f"{page.id}: la página ha cambiado de formato")

    title = page.title
    published_at = None
    if page.format is PageFormat.INE_PRESS:
        period = _text(soup.select_one("#periodo"))
        _check_period(page, period)
        title = f"{_text(soup.select_one('#titulo'))}. {period}"
        published_at = _parse_date(_text(soup.select_one(".fecha")))
        if published_at is None:
            raise InvalidPage(f"{page.id}: falta la fecha de publicación")

    reader = _Reader(page, title, published_at=published_at)
    roots = root.select("article") if page.format is PageFormat.INE_PRESS else [root]
    try:
        for part in roots:
            reader.read(part)
    except RecursionError:
        raise InvalidPage(f"{page.id}: hay demasiados elementos anidados") from None
    if not reader.sections:
        raise InvalidPage(f"{page.id}: no queda texto útil")

    suspicions = []
    if reader.hidden_text:
        suspicions.append(Suspicion.HIDDEN_TEXT)
    if any(contains_orders(block.text) for _, blocks in reader.sections for block in blocks):
        suspicions.append(Suspicion.ORDERS)
    return Document(
        id=page.id,
        source=page.source,
        type=page.type,
        title=title,
        url=page.url,
        license=page.license,
        language=page.language,
        reference_period=page.reference_period,
        published_at=reader.published_at,
        retrieved_at=retrieved_at,
        sections=tuple(Section(name, tuple(blocks)) for name, blocks in reader.sections),
        suspicions=tuple(suspicions),
    )
