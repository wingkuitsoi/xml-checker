"""
xml_diff.py — Compare two XML objects parsed from files and produce a diff report.

Provides build_report() to compare two ET.Element trees and generate a detailed diff report covering:

  • Tag count summary: total nested tags, tags only in object 1 / only in object 2.
  • Attribute-level diff (level by level): every element present in both trees is compared attribute by attribute;
    differing values are listed.

Usage:
    python xml_diff.py <file1.xml|file1.txt> <file2.xml|file2.txt> [output.txt] [--tag-key=<attr>]

Python: 3.12
Author: Wing Kui, Tsoi
Coauthor: AI
Last Updated: 2026-12-05
"""

import sys
import xml.etree.ElementTree as ET
from collections import defaultdict


# ----- Tree diff -----


def elem_label(elem: ET.Element, tag_key: str = "id") -> str:
    """Return a human-readable label for *elem* used to build element paths.

    Args:
        elem:    The XML element to label.
        tag_key: Attribute whose value is appended to the tag name (e.g. "id", "name"). Defaults to "id".

    Returns:
        "{elem.tag}[{value}]" when the attribute exists, else "{elem.tag}".
    """
    val = elem.get(tag_key)
    return f"{elem.tag}[{val}]" if val else elem.tag


def collect_paths(element: ET.Element, prefix: str = "", tag_key: str = "id") -> dict[str, ET.Element]:
    """Return {path: element} for every descendant of *element*.

    Sibling elements sharing the same tag are disambiguated using tag_key,
    so that duplicate tag names within a parent each receive a unique path.

    Args:
        element: The root XML element whose descendants are collected.
        prefix:  Path string accumulated from parent calls; leave as default for the initial call.
        tag_key: Attribute used to disambiguate sibling elements (e.g. "id", "name"). Defaults to "id".

    Returns:
        A dict mapping each path string to its corresponding element.
    """
    result: dict[str, ET.Element] = {}
    #counter: dict[str, int] = defaultdict(int)

    for child in element:
        label = elem_label(child, tag_key)
        #idx = counter[label]
        #counter[label] += 1
        #path = f"{prefix}/{label}#{idx}" # show position by index
        path = f"{prefix}/{label}"
        result[path] = child
        result.update(collect_paths(child, path, tag_key))

    return result


def find_diff(obj1: ET.Element, obj2: ET.Element, tag_key: str = "id"):
    """Compare *obj1* and *obj2*, returning a minimal diff result.

    Args:
        obj1:    First XML element tree to compare.
        obj2:    Second XML element tree to compare.
        tag_key: Attribute used to build unique element paths (e.g. "id", "name"). Defaults to "id".

    Returns:
        A tuple of (all_paths, paths1, paths2, common, only1, only2, total_attr_diffs).
    """
    paths1 = collect_paths(obj1, tag_key=tag_key)
    paths2 = collect_paths(obj2, tag_key=tag_key)

    set1 = set(paths1.keys())
    set2 = set(paths2.keys())
    common = set1 & set2
    only1 = sorted(set1 - set2)
    only2 = sorted(set2 - set1)
    all_paths = sorted(set1 | set2)

    total_attr_diffs = 0
    for path in common:
        e1, e2 = paths1[path], paths2[path]
        for attr in set(e1.attrib) | set(e2.attrib):
            if e1.get(attr) != e2.get(attr):
                total_attr_diffs += 1

    return all_paths, paths1, paths2, common, only1, only2, total_attr_diffs


# ----- Report -----


def build_report(obj1: ET.Element, obj2: ET.Element, tag_key: str = "id") -> str:
    """Compare *obj1* and *obj2*; return the full report as a single string.

    Args:
        obj1:    First XML element tree to compare.
        obj2:    Second XML element tree to compare.
        tag_key: Attribute used to build unique element paths (e.g. "id", "name"). Defaults to "id".

    Returns:
        The formatted diff report as a single string.
    """
    all_paths, paths1, paths2, common, only1, only2, total_attr_diffs = find_diff(obj1, obj2, tag_key)

    if not all_paths:
        return "Both objects are empty, so there is nothing to compare."

    sep = "-" * 45

    # Report summary.
    lines: list[str] = [
        "===== XML OBJECT COMPARISON REPORT =====",
        "",
        "REPORT SUMMARY",
        sep,
        f"  Total tags                          : {len(all_paths)}",
        f"  Total tags in object 1              : {len(paths1)}",
        f"  Total tags in object 2              : {len(paths2)}",
        f"  Total common/shared tags            : {len(common)}",
        f"  Total tags only in object 1         : {len(only1)}",
        f"  Total tags only in object 2         : {len(only2)}",
        f"  Total unique/non-shared tags        : {len(only1) + len(only2)}",
        f"  Total attribute differences         : {total_attr_diffs}",
        "",
    ]

    # Tag-level differences.
    lines += ["TAG DIFFERENCES", sep]
    if not only1 and not only2:
        lines.append("  Both objects have exactly the same tags.")
    else:
        if only1:
            lines.append("  Tags present in object 1 but NOT in object 2:")
            lines += [f"    \u2022 {p.lstrip('/')}" for p in only1]
        if only2:
            lines.append("  Tags present in object 2 but NOT in object 1:")
            lines += [f"    \u2022 {p.lstrip('/')}" for p in only2]
    lines.append("")

    # Attribute-level differences.
    lines += ["ATTRIBUTE DIFFERENCES", sep]
    any_diff = False
    level_map: dict[int, list[str]] = defaultdict(list)
    for p in all_paths:
        level_map[p.count("/")].append(p)

    for depth in sorted(level_map.keys()):
        for path in level_map[depth]:
            e1 = paths1.get(path)
            e2 = paths2.get(path)

            if e1 is None or e2 is None:
                continue

            # Compare attributes one by one.
            attr_diffs: list[str] = []
            for attr in sorted(set(e1.attrib.keys()) | set(e2.attrib.keys())):
                v1, v2 = e1.get(attr), e2.get(attr)
                if v1 != v2:
                    attr_diffs.append(f"      {attr}:  obj1={v1!r}  obj2={v2!r}")

            if attr_diffs:
                any_diff = True
                lines.append(f"  {path.lstrip('/')}")
                lines.extend(attr_diffs)
                lines.append("")

    if not any_diff:
        lines += ["  Both elements are exactly the same.", ""]

    lines += ["===== END OF REPORT ====="]
    return "\n".join(lines)


def save_report(report: str, report_path: str) -> None:
    """Save the report to a file."""
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(report)
        fh.write("\n")


# ----- Main: shows an example of how to use the script. -----


def main() -> None:
    """Entry point: compare two XML/text files and save the diff report to an output file.

    Optional flag:
        --tag-key=<attr>  Attribute used to disambiguate sibling elements in the path map (default: "id").
                          Example: --tag-key=name
    """
    from xml_parser import parse_file, display_elements

    # Extract --tag-key=<value> flag from argv before positional parsing.
    tag_key = "id"
    filtered_argv = []
    for arg in sys.argv[1:]:
        if arg.startswith("--tag-key="):
            tag_key = arg.split("=", 1)[1]
        else:
            filtered_argv.append(arg)

    if len(filtered_argv) < 2:
        print("Usage: python xml_diff.py <file1.xml|file1.txt> <file2.xml|file2.txt> [output.txt] [--tag-key=<attr>]")
        sys.exit(1)

    file1 = filtered_argv[0]
    file2 = filtered_argv[1]
    report_path = filtered_argv[2] if len(filtered_argv) > 2 else "output.txt"

    try:
        print(f"Parsing {file1}...")
        elements1 = parse_file(file1)
    except FileNotFoundError:
        print(f"Error: file not found — {file1}")
        sys.exit(1)
    except ET.ParseError as exc:
        print(f"Error: could not parse XML — {exc}")
        sys.exit(1)

    try:
        print(f"Parsing {file2}...")
        elements2 = parse_file(file2)
    except FileNotFoundError:
        print(f"Error: file not found — {file2}")
        sys.exit(1)
    except ET.ParseError as exc:
        print(f"Error: could not parse XML — {exc}")
        sys.exit(1)

    # Display the parsed elements.
    display_elements(elements1)
    display_elements(elements2)

    # Find the differences and build a report.
    report = build_report(elements1, elements2, tag_key)

    # Print the report to the console.
    print(report)

    # Save the report to a file.
    save_report(report, report_path)
    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()
