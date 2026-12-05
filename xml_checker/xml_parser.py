"""
xml_parser.py — Parse an XML/text file into ET.Element objects,
stripping comments and other non-element constructs before parsing.

Pre-processing pipeline (applied in order):
  1. strip_comments                 — removes <!-- ... -->
  2. strip_doctype                  — removes <!DOCTYPE ... [ ... ]>
  3. strip_processing_instructions  — removes <?foo ... ?> (keeps <?xml ...?>)
  4. strip_xml_declaration          — removes <?xml ...?> (safe to wrap in root)
  5. strip_entity_refs              — removes custom &entity; references

Python: 3.12
Author: Wing Kui, Tsoi
Coauthor: AI
Last Updated: 2026-12-05
"""

import re
import sys
import xml.etree.ElementTree as ET


# ----- Pre-processing helpers -----


def strip_comments(content: str) -> str:
    """Remove XML comments: <!-- ... -->"""
    return re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)


def strip_doctype(content: str) -> str:
    """Remove DOCTYPE declaration including optional internal DTD subset [...].

    Uses [^[>]* to skip the keyword/identifiers before the optional subset,
    avoiding accidental matches on '>' characters inside the subset.
    """
    return re.sub(r"<!DOCTYPE\b[^[>]*(?:\[[^\]]*\])?\s*>", "", content, flags=re.DOTALL)


def strip_processing_instructions(content: str) -> str:
    """Remove processing instructions (<?...?>) except the XML declaration."""
    return re.sub(r"<\?(?!xml\b).*?\?>", "", content, flags=re.DOTALL)


def strip_xml_declaration(content: str) -> str:
    """Remove the XML declaration (<?xml ...?>) from the start of a document.

    Required before wrapping content in a synthetic root element,
    since an XML declaration is only valid at the very start of a document.
    """
    return re.sub(r"^\s*<\?xml\b.*?\?>", "", content, flags=re.DOTALL)


def strip_entity_refs(content: str) -> str:
    """Remove custom named entity references (&foo;), preserving built-in XML entities."""
    builtin = {"amp", "lt", "gt", "apos", "quot"}
    return re.sub(
        r"&([a-zA-Z_][a-zA-Z0-9._-]*);",
        lambda m: m.group(0) if m.group(1) in builtin else "",
        content,
    )


def preprocess(content: str) -> str:
    """Apply the full pre-processing pipeline to raw file content."""
    content = strip_comments(content)
    content = strip_doctype(content)
    content = strip_processing_instructions(content)
    content = strip_xml_declaration(content)
    content = strip_entity_refs(content)
    return content


# ----- Namespace handling -----


def strip_namespaces(element: ET.Element) -> None:
    """Strip namespace URIs from tag names and attribute keys, in-place, for easy queries."""
    if "}" in element.tag:
        element.tag = element.tag.split("}", 1)[1]
    element.attrib = {
        (k.split("}", 1)[1] if "}" in k else k): v
        for k, v in element.attrib.items()
    }
    for child in element:
        strip_namespaces(child)


# ----- Parsing -----


def parse_file(file_path: str) -> list[ET.Element]:
    """Read and parse a file, returning a list of top-level ET.Element objects.

    Files with multiple root-level elements are supported by wrapping the
    content in a temporary <_root_> element before parsing,
    then returning its children.
    """
    with open(file_path, "r", encoding="utf-8") as fh:
        content = fh.read()

    content = preprocess(content)
    wrapped = ET.fromstring(f"<_root_>{content}</_root_>")
    elements = list(wrapped)
    for element in elements:
        strip_namespaces(element)
    return elements


# ----- Output -----


def display_element(element: ET.Element) -> None:
    """Print a single XML element to stdout with 2-space indentation."""
    ET.indent(element, space="  ")
    print(ET.tostring(element, encoding="unicode"))


def display_elements(elements: list[ET.Element]) -> None:
    """Print each XML element to stdout with 2-space indentation."""
    for element in elements:
        display_element(element)


def save_elements_to_file(elements: list[ET.Element], file_path: str = "output.txt") -> None:
    """Save formatted XML elements to a file."""
    with open(file_path, "w", encoding="utf-8") as fh:
        for element in elements:
            ET.indent(element, space="  ")
            fh.write(ET.tostring(element, encoding="unicode"))
            fh.write("\n")


# ----- Main: shows an example of how to use the script. -----


def main() -> None:
    """Entry point: parse an XML/text file from argv and save elements to an output file."""
    if len(sys.argv) < 2:
        print("Usage: python xml_parser.py <file.xml|file.txt> [output.txt]")
        sys.exit(1)

    file_path = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output.txt"

    try:
        print(f"Parsing {file_path}...")
        elements = parse_file(file_path)
    except FileNotFoundError:
        print(f"Error: file not found — {file_path}")
        sys.exit(1)
    except ET.ParseError as exc:
        print(f"Error: could not parse XML — {exc}")
        sys.exit(1)

    # Display the parsed elements.
    print()
    display_elements(elements)
    print(f"Parsed {len(elements)} XML root element(s)")
    print(f"Element(s): {elements}")

    # Save the parsed elements to a file.
    save_elements_to_file(elements, output_file)
    print(f"Element(s) saved to {output_file}")


if __name__ == "__main__":
    main()
