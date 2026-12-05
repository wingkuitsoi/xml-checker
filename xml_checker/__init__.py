"""
xml-checker — A Python toolkit for parsing and comparing XML files.

Modules:
    xml_parser: Parse XML/text files into ET.Element objects with robust pre-processing.
    xml_diff:   Compare two parsed XML objects and produce a structured diff report.
"""

from .xml_parser import (
    parse_file,
    display_element,
    display_elements,
    save_elements_to_file,
    preprocess,
    strip_comments,
    strip_doctype,
    strip_processing_instructions,
    strip_xml_declaration,
    strip_entity_refs,
    strip_namespaces,
)
from .xml_diff import (
    build_report,
    save_report,
    find_diff,
    collect_paths,
    elem_label,
)

__all__ = [
    # xml_parser
    "parse_file",
    "display_element",
    "display_elements",
    "save_elements_to_file",
    "preprocess",
    "strip_comments",
    "strip_doctype",
    "strip_processing_instructions",
    "strip_xml_declaration",
    "strip_entity_refs",
    "strip_namespaces",
    # xml_diff
    "build_report",
    "save_report",
    "find_diff",
    "collect_paths",
    "elem_label",
]
