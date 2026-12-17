"""
Text corpus loaders returning one common ``Corpus`` for text mining.

A ``Corpus`` is a list of ``Document`` (id, text, metadata such as date, source
and label). Loaders:

- ``from_huggingface(name, ...)``: a Hugging Face dataset by name. CSV, JSON and
  Parquet files of the dataset repository are read directly (no loading script,
  no ``trust_remote_code``). Small Polish sets that exist on the Hub:
  ``allegro/klej-polemo2-in`` and ``allegro/klej-polemo2-out`` (hotel, medicine
  reviews with sentiment; CSV ``sentence,target``) and
  ``clarin-pl/polemo2-official`` (the same reviews as ``.txt`` files, which this
  loader reads as lines of text with a ``__label__`` prefix).
- ``from_wikipedia(titles, lang)``: Wikipedia pages by title (``knowledge.wikimedia``).
- ``from_folder(path)``: local ``*.txt`` / ``*.md`` files (UTF-8).
- ``from_sjp(path)``: the SJP.pl Polish word list, only when the file is present,
  see ``SJP_SOURCES``. It is never downloaded by this module.
- ``parse_sjp_odmiany(lines)`` / ``load_sjp_odmiany(path)``: the SJP "odmiany" list as
  ``(base form, forms)`` entries with a ``SJPInflections`` lookup.

The corpus converts to what the text-mining functions take with ``texts()``.
"""
import csv
import io
import json
import sys
import zipfile
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple, Union

from .._optional import require

# The sjp.pl word lists (checked 2026-12-13). Licences, to choose from: GPL 2 or
# CC BY 4.0 (growy, games), CC BY 4.0 (odmiany, inflected forms). The file name
# carries the date of the release and changes every few weeks.
SJP_SOURCES = {
    "growy": {
        "page": "https://sjp.pl/sl/growy/",
        "file": "https://sjp.pl/sl/growy/sjp-YYYYMMDD.zip",
        "size_mb": 8.6,
        "content": "words allowed in word games (slowa.txt), one per line",
    },
    "odmiany": {
        "page": "https://sjp.pl/sl/odmiany/",
        "file": "https://sjp.pl/sl/odmiany/sjp-odm-YYYYMMDD.zip",
        "size_mb": 12.8,
        "content": "base forms with inflected forms (odm.txt), one entry per line",
    },
}
MAX_DOWNLOAD_MB = 50


@dataclass
class Document:
    """One text with an id and free metadata (date, source, label, ...)."""
    id: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Corpus:
    """A named list of documents."""
    name: str
    documents: List[Document] = field(default_factory=list)

    def __len__(self) -> int:
        """Number of documents."""
        return len(self.documents)

    def __iter__(self) -> Iterator[Document]:
        """Iterate over the documents."""
        return iter(self.documents)

    def texts(self) -> List[str]:
        """The document texts, as the text-mining functions take them."""
        return [d.text for d in self.documents]

    def ids(self) -> List[str]:
        """The document ids."""
        return [d.id for d in self.documents]

    def filter(self, **metadata: Any) -> "Corpus":
        """Documents whose metadata equals every given key and value."""
        kept = [d for d in self.documents
                if all(d.metadata.get(k) == v for k, v in metadata.items())]
        return Corpus(self.name, kept)


def _read_table(path: Path, text_column: Optional[str],
                label_column: Optional[str]) -> List[Dict[str, Any]]:
    """Rows of a CSV, JSON or JSON-lines file as dicts."""
    suffix = path.suffix.lower()
    if suffix == ".csv":
        csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
        with path.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    if suffix in (".json", ".jsonl"):
        raw = path.read_text(encoding="utf-8")
        if suffix == ".jsonl":
            return [json.loads(line) for line in raw.splitlines() if line.strip()]
        data = json.loads(raw)
        return data if isinstance(data, list) else data.get("data", [])
    if suffix == ".parquet":
        return require("pandas").read_parquet(path).to_dict("records")
    if suffix == ".txt":
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            label = None
            if line.startswith("__label__") and " " in line:
                label, line = line.split(" ", 1)
                label = label[len("__label__"):]
            rows.append({text_column or "text": line, label_column or "label": label})
        return rows
    raise ValueError(f"unsupported file type: {path.name}")


def from_huggingface(name: str, split: str = "train", *, text_column: str = "sentence",
                     label_column: str = "target", limit: Optional[int] = None,
                     files: Optional[Sequence[str]] = None) -> Corpus:
    """Corpus from a Hugging Face dataset repository, by name.

    ``split`` picks the file named ``<split>.csv`` (also ``.json``, ``.jsonl``,
    ``.parquet``); ``files`` lists explicit repository file names instead (e.g.
    ``["data/Nhotels.text.dev.txt"]``). The text of a row is ``text_column``, its
    label goes to metadata ``label``, other columns go to metadata as they are.
    Files are cached by ``huggingface_hub``; an offline machine needs them cached.
    """
    hub = require("huggingface_hub")
    if files is None:
        listed = hub.HfApi().list_repo_files(name, repo_type="dataset")
        files = [f for f in listed if Path(f).stem == split
                 and Path(f).suffix in (".csv", ".json", ".jsonl", ".parquet")][:1]
        if not files:
            raise FileNotFoundError(f"{name}: no file for split {split!r} in {listed[:10]}")
    documents: List[Document] = []
    for file_name in files:
        local = Path(hub.hf_hub_download(name, file_name, repo_type="dataset"))
        for number, row in enumerate(_read_table(local, text_column, label_column)):
            row = dict(row)
            text = row.pop(text_column, None)
            if text is None:
                raise KeyError(f"{name}/{file_name}: no column {text_column!r}, "
                               f"columns are {sorted(row)}")
            metadata = {"source": f"hf:{name}/{file_name}"}
            if label_column in row:
                metadata["label"] = row.pop(label_column)
            metadata.update(row)
            documents.append(Document(f"{name}/{Path(file_name).stem}/{number}",
                                      str(text), metadata))
            if limit is not None and len(documents) >= limit:
                return Corpus(name, documents)
    return Corpus(name, documents)


def from_wikipedia(titles: Sequence[str], lang: str = "en") -> Corpus:
    """Corpus of Wikipedia pages by title; a missing page is skipped (see metadata of the rest)."""
    from ..knowledge.wikimedia import wikipedia_page  # pylint: disable=import-outside-toplevel
    documents = []
    for title in titles:
        page = wikipedia_page(title, lang=lang, with_links=False)
        if page is not None and page.text:
            documents.append(Document(page.title, page.text,
                                      {"source": page.url, "lang": lang}))
    return Corpus(f"wikipedia:{lang}", documents)


def from_folder(path: Union[str, Path], patterns: Sequence[str] = ("*.txt", "*.md"),
                recursive: bool = True) -> Corpus:
    """Corpus of local text files; the id is the path relative to ``path``.

    Metadata: ``source`` (absolute path) and ``date`` (modification time, ISO).
    """
    root = Path(path)
    if not root.is_dir():
        raise FileNotFoundError(f"not a folder: {root}")
    finder = root.rglob if recursive else root.glob
    files = sorted({f for pattern in patterns for f in finder(pattern) if f.is_file()})
    documents = []
    for file in files:
        stamp = file.stat().st_mtime
        date = datetime.fromtimestamp(stamp).date().isoformat()
        documents.append(Document(file.relative_to(root).as_posix(),
                                  file.read_text(encoding="utf-8"),
                                  {"source": str(file.resolve()), "date": date}))
    return Corpus(root.name, documents)


def from_sjp(path: Union[str, Path], limit: Optional[int] = None) -> Optional[Corpus]:
    """Corpus of the SJP.pl word list, one document per word or entry.

    ``path`` is the downloaded ``sjp-*.zip`` (its first ``.txt`` is read) or the
    unpacked text file. Returns ``None`` when the file is not there, so callers
    can treat the list as optional. Nothing is downloaded: get the file from
    ``SJP_SOURCES`` (under ``MAX_DOWNLOAD_MB``) and give its path.
    """
    file = Path(path).expanduser()
    if not file.is_file():
        return None
    if zipfile.is_zipfile(file):
        with zipfile.ZipFile(file) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".txt")]
            if not names:
                raise ValueError(f"{file}: no .txt file inside")
            with archive.open(names[0]) as raw:
                lines = io.TextIOWrapper(raw, encoding="utf-8").read().splitlines()
    else:
        lines = file.read_text(encoding="utf-8").splitlines()
    documents = []
    for number, line in enumerate(lines):
        if line.strip():
            documents.append(Document(f"sjp/{number}", line.strip(),
                                      {"source": "sjp.pl", "lang": "pl"}))
            if limit is not None and len(documents) >= limit:
                break
    return Corpus("sjp.pl", documents)


@dataclass
class SJPInflections:
    """Lookup over SJP "odmiany" entries: base form -> forms, and form -> base forms."""
    entries: Dict[str, List[str]] = field(default_factory=dict)
    _by_form: Dict[str, List[str]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        """Build the reverse index (form -> base forms) from ``entries``."""
        for base, forms in self.entries.items():
            for form in {base, *forms}:
                self._by_form.setdefault(form, []).append(base)

    def __len__(self) -> int:
        """Number of entries (base forms)."""
        return len(self.entries)

    def forms(self, base: str) -> List[str]:
        """Inflected forms of a base form (empty list when unknown)."""
        return list(self.entries.get(base, []))

    def bases(self, form: str) -> List[str]:
        """Base forms that list ``form`` (a lemma lookup); a form may have several."""
        return list(self._by_form.get(form, []))


def parse_sjp_odmiany(lines: Iterable[str]) -> List[Tuple[str, List[str]]]:
    """Parse raw SJP odmiany lines into ``(base form, forms)``.

    A line is the base form followed by its forms, separated by commas
    (``abakus, abakusa, abakusowi``); the format is the one documented on sjp.pl and
    was NOT checked against the real ``odm.txt`` (not cached here). Blank lines are
    skipped, spaces around items are stripped, empty items and repeated forms are
    dropped (order kept) and the base form is not repeated in its own forms.
    """
    entries: List[Tuple[str, List[str]]] = []
    for line in lines:
        items = [item.strip() for item in line.split(",")]
        items = [item for item in items if item]
        if not items:
            continue
        base, seen = items[0], {items[0]}
        forms = []
        for item in items[1:]:
            if item not in seen:
                seen.add(item)
                forms.append(item)
        entries.append((base, forms))
    return entries


def load_sjp_odmiany(path: Union[str, Path]) -> Optional[SJPInflections]:
    """``SJPInflections`` from a downloaded odmiany ``.zip`` or ``.txt``; ``None`` if absent.

    Reuses ``from_sjp`` for reading, so nothing is downloaded. When a base form
    appears on several lines (homographs) their forms are merged.
    """
    corpus = from_sjp(path)
    if corpus is None:
        return None
    merged: Dict[str, List[str]] = {}
    for base, forms in parse_sjp_odmiany(corpus.texts()):
        known = merged.setdefault(base, [])
        known.extend(f for f in forms if f not in known)
    return SJPInflections(merged)
