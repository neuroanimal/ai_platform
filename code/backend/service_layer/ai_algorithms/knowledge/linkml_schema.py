"""
LinkML schemas (https://linkml.io): one YAML schema to OWL, SHACL, Python and a validator.

- ``to_owl(schema)``, ``to_shacl(schema)``: Turtle text; the SHACL output can be given
  straight to ``shacl.validate``, the OWL output to ``Ontology.load``;
- ``to_python(schema)``: dataclass source code of the schema's classes;
- ``validate_data(schema, data, target_class)``: checks a dict (or list of dicts) against
  a class of the schema and returns a ``LinkMLReport`` (never raises on invalid data).

``schema`` is LinkML YAML text or a path to a schema file. The ``linkml`` package is
imported on first use.
"""
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Union

from .._optional import require


@dataclass
class LinkMLIssue:
    """One validation message."""
    message: str
    severity: str


@dataclass
class LinkMLReport:
    """Result of validating data against a LinkML class."""
    valid: bool
    issues: List[LinkMLIssue] = field(default_factory=list)


def _source(schema: Union[str, os.PathLike]) -> str:
    """Schema YAML text (reads the file when ``schema`` is a path)."""
    if isinstance(schema, os.PathLike) or (isinstance(schema, str) and "\n" not in schema
                                           and os.path.exists(schema)):
        with open(schema, encoding="utf-8") as handle:
            return handle.read()
    return str(schema)


def to_owl(schema: Union[str, os.PathLike]) -> str:
    """OWL ontology of the schema as Turtle."""
    generators = require("linkml.generators", "linkml")
    return generators.OwlSchemaGenerator(
        _source(schema), skip_vacuous_local_range_axioms=True,
        skip_vacuous_min_zero_cardinality_axioms=True,
        consolidate_cardinality_axioms=True).serialize()


def to_shacl(schema: Union[str, os.PathLike]) -> str:
    """SHACL shapes of the schema as Turtle."""
    generators = require("linkml.generators", "linkml")
    return generators.ShaclGenerator(_source(schema)).serialize()


def to_python(schema: Union[str, os.PathLike]) -> str:
    """Python dataclasses source code of the schema."""
    generators = require("linkml.generators", "linkml")
    return generators.PythonGenerator(_source(schema)).serialize()


def validate_data(schema: Union[str, os.PathLike], data: Any, target_class: str) -> LinkMLReport:
    """Validate ``data`` (dict or list of dicts) as instances of ``target_class``."""
    validator = require("linkml.validator", "linkml")
    report = validator.validate(data, _source(schema), target_class)
    issues: List[LinkMLIssue] = [
        LinkMLIssue(result.message, str(getattr(result.severity, "value", result.severity)))
        for result in report.results]
    return LinkMLReport(not issues, issues)


def class_names(schema: Union[str, os.PathLike]) -> Dict[str, List[str]]:
    """Map every class of the schema to the names of its slots."""
    view_module = require("linkml_runtime.utils.schemaview", "linkml-runtime")
    view = view_module.SchemaView(_source(schema))
    return {name: [slot.name for slot in view.class_induced_slots(name)]
            for name in view.all_classes()}
