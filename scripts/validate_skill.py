import argparse
import json
import os
from pathlib import Path
import re
import sys

MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
MAX_BODY_LINES = 500
MAX_BODY_APPROX_TOKENS = 5000
CHARS_PER_APPROX_TOKEN = 4
REFERENCE_TOC_LINE_THRESHOLD = 100
TOC_SCAN_LINE_LIMIT = 40
MIN_TOC_BULLET_COUNT = 3
LATIN_TO_CJK_HEURISTIC_RATIO = 5

VAGUE_SKILL_NAMES = frozenset({
    "helper",
    "utils",
    "tools",
    "data",
    "files",
    "documents",
    "misc",
    "general",
})

STANDARD_ROOT_DOC_NAMES = frozenset({
    "SKILL.md",
    "README.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "LICENSE.md",
    "CODE_OF_CONDUCT.md",
})

EXTERNAL_SCHEME_PREFIXES = (
    "http://",
    "https://",
    "mailto:",
    "tel:",
    "data:",
    "file://",
)

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
XML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9_.:-]*(?:\s[^>]*)?/?>")
WINDOWS_PATH_RE = re.compile(r"\b(?:scripts|references|reference|assets|docs|examples)\\[A-Za-z0-9_.-]+")
PRONOUN_RE = re.compile(r"\b(?:i|i'm|i've|my|we|our|you|your|you're)\b", re.IGNORECASE)
DATE_GATED_RE = re.compile(
    r"\b(?:before|after)\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+20\d{2}\b",
    re.IGNORECASE,
)
MARKDOWN_LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\n]+)\)")
BACKTICK_SPAN_RE = re.compile(r"`([^`\n]+)`")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
TOC_HEADING_RE = re.compile(
    r"^#{1,6}\s*(?:(?:table\s+of\s+contents|contents|toc)\b|目錄|目录|目次)",
    re.IGNORECASE,
)
TOC_ANCHOR_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\[[^\]]+\]\(#[^)]+\)")
LEGACY_HEADING_RE = re.compile(r"\b(?:legacy|old\s+patterns|deprecated|historical)\b", re.IGNORECASE)
TOP_LEVEL_YAML_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:(.*)$")
NESTED_YAML_RE = re.compile(r"^\s+([A-Za-z0-9_.-]+)\s*:(.*)$")
LIST_ITEM_YAML_RE = re.compile(r"^\s+-\s+(.*)$")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def is_cjk_char(ch):
    code = ord(ch)
    return (
        (0x3040 <= code <= 0x30FF)
        or (0x3400 <= code <= 0x4DBF)
        or (0x4E00 <= code <= 0x9FFF)
        or (0xF900 <= code <= 0xFAFF)
        or (0xAC00 <= code <= 0xD7AF)
        or (0xFF00 <= code <= 0xFFEF)
    )


def count_script_chars(text):
    cjk_count = 0
    latin_count = 0
    other_count = 0
    for ch in text:
        if is_cjk_char(ch):
            cjk_count += 1
        elif ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            latin_count += 1
        elif not ch.isspace():
            other_count += 1
    return cjk_count, latin_count, other_count


def estimate_approx_tokens(text):
    cjk_count, latin_count, other_count = count_script_chars(text)
    return cjk_count + ((latin_count + other_count) // CHARS_PER_APPROX_TOKEN)


def is_primarily_latin(text):
    cjk_count, latin_count, _ = count_script_chars(text)
    return latin_count > 0 and (cjk_count == 0 or latin_count >= cjk_count * LATIN_TO_CJK_HEURISTIC_RATIO)


def strip_inline_code_spans(text):
    result = []
    idx = 0
    length = len(text)
    while idx < length:
        if text[idx] == "`":
            tick_end = idx
            while tick_end < length and text[tick_end] == "`":
                tick_end += 1
            tick_count = tick_end - idx
            search_pos = tick_end
            matched_close = -1
            while search_pos < length:
                if text[search_pos] == "`":
                    close_end = search_pos
                    while close_end < length and text[close_end] == "`":
                        close_end += 1
                    if close_end - search_pos == tick_count:
                        matched_close = close_end
                        break
                    search_pos = close_end
                else:
                    search_pos += 1
            if matched_close != -1:
                for ch in text[idx:matched_close]:
                    result.append("\n" if ch == "\n" else " ")
                idx = matched_close
                continue
        result.append(text[idx])
        idx += 1
    return "".join(result)


def strip_fenced_code_blocks(text):
    output_lines = []
    active_fence_char = ""
    active_fence_len = 0
    for line in text.splitlines():
        if active_fence_char:
            stripped = line.strip()
            if len(stripped) >= active_fence_len and set(stripped) == {active_fence_char}:
                active_fence_char = ""
                active_fence_len = 0
            output_lines.append("")
            continue
        match = FENCE_RE.match(line)
        if match:
            fence_token = match.group(1)
            trailing = match.group(2)
            if fence_token[0] == "`" and "`" in trailing:
                output_lines.append(line)
                continue
            active_fence_char = fence_token[0]
            active_fence_len = len(fence_token)
            output_lines.append("")
            continue
        output_lines.append(line)
    return "\n".join(output_lines)


def unquote_yaml_scalar(raw_value):
    value = raw_value.strip()
    if not value:
        return "", None
    if value[0] in ('"', "'"):
        quote_char = value[0]
        if len(value) < 2 or value[-1] != quote_char:
            return None, f"Unclosed {quote_char} quote in YAML frontmatter value."
        inner = value[1:-1]
        if quote_char == '"':
            inner = (
                inner.replace('\\"', '"')
                .replace("\\n", "\n")
                .replace("\\t", "\t")
                .replace("\\\\", "\\")
            )
        else:
            inner = inner.replace("''", "'")
        return inner, None
    return value, None


def fold_block_lines(block_lines, style, chomp):
    if not block_lines:
        return ""
    non_empty = [ln for ln in block_lines if ln.strip()]
    if not non_empty:
        return ""
    min_indent = min(len(ln) - len(ln.lstrip(" ")) for ln in non_empty)
    dedented = [ln[min_indent:] if len(ln) >= min_indent else "" for ln in block_lines]
    if style == "|":
        joined = "\n".join(dedented)
    else:
        paragraphs = []
        current = []
        for ln in dedented:
            if not ln.strip():
                if current:
                    paragraphs.append(" ".join(current))
                    current = []
                else:
                    paragraphs.append("")
            else:
                current.append(ln.strip())
        if current:
            paragraphs.append(" ".join(current))
        joined = "\n".join(paragraphs)
    if chomp == "-":
        return joined.rstrip("\n")
    return joined


def parse_frontmatter(raw_text):
    normalized = raw_text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, normalized, ["Missing YAML frontmatter opening delimiter '---' on line 1."]

    close_idx = -1
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            close_idx = idx
            break
    if close_idx == -1:
        return None, normalized, ["Unclosed YAML frontmatter: missing closing '---' delimiter."]

    fm_lines = lines[1:close_idx]
    body_text = "\n".join(lines[close_idx + 1 :])
    data = {}
    errors = []

    idx = 0
    total = len(fm_lines)
    while idx < total:
        line = fm_lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue
        if line[0] in (" ", "\t"):
            errors.append(f"Unexpected indentation on frontmatter line {idx + 2}: {line!r}")
            idx += 1
            continue

        top_match = TOP_LEVEL_YAML_RE.match(line)
        if not top_match:
            errors.append(f"Malformed YAML frontmatter line {idx + 2}: {line!r}")
            idx += 1
            continue

        key = top_match.group(1)
        if key in data:
            errors.append(f"Duplicate frontmatter key '{key}'.")
        rest = top_match.group(2).strip()

        if rest in (">", ">-", ">+", "|", "|-", "|+"):
            style = rest[0]
            chomp = rest[1:] if len(rest) > 1 else ""
            block_lines = []
            idx += 1
            while idx < total:
                nxt = fm_lines[idx]
                if nxt.strip() == "" or nxt.startswith((" ", "\t")):
                    block_lines.append(nxt)
                    idx += 1
                else:
                    break
            data[key] = fold_block_lines(block_lines, style, chomp)
            continue

        if rest == "":
            nested_dict = {}
            nested_list = []
            saw_dict = False
            saw_list = False
            idx += 1
            while idx < total:
                nxt = fm_lines[idx]
                if not nxt.strip() or nxt.lstrip().startswith("#"):
                    idx += 1
                    continue
                if not nxt.startswith((" ", "\t")):
                    break
                list_match = LIST_ITEM_YAML_RE.match(nxt)
                nested_match = NESTED_YAML_RE.match(nxt)
                if list_match:
                    saw_list = True
                    val, err = unquote_yaml_scalar(list_match.group(1))
                    if err:
                        errors.append(err)
                    else:
                        nested_list.append(val)
                elif nested_match:
                    saw_dict = True
                    sub_key = nested_match.group(1)
                    sub_val, err = unquote_yaml_scalar(nested_match.group(2))
                    if err:
                        errors.append(err)
                    else:
                        nested_dict[sub_key] = sub_val
                else:
                    errors.append(f"Malformed nested YAML line {idx + 2}: {nxt!r}")
                idx += 1
            if saw_dict and saw_list:
                errors.append(f"Mixed mapping and sequence under YAML key '{key}'.")
            elif saw_dict:
                data[key] = nested_dict
            elif saw_list:
                data[key] = nested_list
            else:
                data[key] = ""
            continue

        scalar_val, err = unquote_yaml_scalar(rest)
        if err:
            errors.append(err)
            idx += 1
            continue

        continuation_parts = [scalar_val]
        is_quoted = rest.startswith(('"', "'"))
        idx += 1
        if not is_quoted:
            while idx < total:
                nxt = fm_lines[idx]
                if nxt.startswith((" ", "\t")) and nxt.strip() and not nxt.lstrip().startswith("#"):
                    continuation_parts.append(nxt.strip())
                    idx += 1
                else:
                    break
        data[key] = " ".join(part for part in continuation_parts if part)

    return data, body_text, errors


def normalize_link_target(raw_target):
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        close_pos = target.find(">")
        target = target[1:close_pos].strip()
    else:
        title_match = re.match(r'^(\S+)\s+(?:"[^"]*"|\'[^\']*\')\s*$', target)
        if title_match:
            target = title_match.group(1)
    target = target.split("#", 1)[0].strip()
    return target


def extract_markdown_links(text):
    no_fences = strip_fenced_code_blocks(text)
    no_code = strip_inline_code_spans(no_fences)
    links = []
    for line_num, line in enumerate(no_code.splitlines(), start=1):
        for match in MARKDOWN_LINK_RE.finditer(line):
            is_image = bool(match.group(1))
            label = match.group(2)
            raw_target = match.group(3)
            links.append((line_num, is_image, label, raw_target))
    return links


def collect_backtick_references(text, resolved_root, skill_md_path, direct_ref_paths):
    no_fences = strip_fenced_code_blocks(text)
    for line in no_fences.splitlines():
        for match in BACKTICK_SPAN_RE.finditer(line):
            span = match.group(1).strip()
            if not span or any(ch.isspace() for ch in span):
                continue
            target = span.split("#", 1)[0].strip()
            if (
                not target
                or not target.lower().endswith(".md")
                or target.startswith(EXTERNAL_SCHEME_PREFIXES)
                or "\\" in target
                or target.startswith("/")
                or WINDOWS_DRIVE_RE.match(target)
            ):
                continue
            candidate_path = (resolved_root / target).resolve()
            if candidate_path.is_relative_to(resolved_root) and candidate_path.is_file() and candidate_path != skill_md_path:
                direct_ref_paths.add(candidate_path)


def has_toc_near_top(text):
    no_fences = strip_fenced_code_blocks(text)
    head_lines = no_fences.splitlines()[:TOC_SCAN_LINE_LIMIT]
    anchor_bullets = 0
    for line in head_lines:
        if TOC_HEADING_RE.match(line):
            return True
        if TOC_ANCHOR_BULLET_RE.match(line):
            anchor_bullets += 1
    return anchor_bullets >= MIN_TOC_BULLET_COUNT


def check_windows_paths_and_dates(text, rel_path, errors, warnings):
    no_fences = strip_fenced_code_blocks(text)
    prose_without_code = strip_inline_code_spans(no_fences)
    check_dates = is_primarily_latin(prose_without_code)
    in_legacy_level = None
    details_depth = 0
    for line_num, raw_line in enumerate(no_fences.splitlines(), start=1):
        for win_match in WINDOWS_PATH_RE.finditer(raw_line):
            errors.append(
                f"Windows-style backslash path '{win_match.group(0)}' in {rel_path}:{line_num}. Use forward slashes."
            )

        if not check_dates:
            continue

        prose_line = strip_inline_code_spans(raw_line)

        heading_match = HEADING_RE.match(prose_line)
        if heading_match:
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2)
            if LEGACY_HEADING_RE.search(heading_text):
                in_legacy_level = level
            elif in_legacy_level is not None and level <= in_legacy_level:
                in_legacy_level = None

        details_open = len(re.findall(r"<details\b", prose_line, re.IGNORECASE))
        details_close = len(re.findall(r"</details\s*>", prose_line, re.IGNORECASE))
        details_depth = max(0, details_depth + details_open - details_close)

        if in_legacy_level is None and details_depth == 0:
            date_match = DATE_GATED_RE.search(prose_line)
            if date_match:
                warnings.append(
                    f"Time-sensitive date-gated prose '{date_match.group(0)}' in {rel_path}:{line_num}. Move legacy notes into a Legacy patterns section."
                )


def validate_markdown_links(
    text,
    source_path,
    resolved_root,
    skill_md_path,
    is_root_skill_md,
    direct_ref_paths,
    errors,
):
    rel_source = "SKILL.md" if is_root_skill_md else source_path.relative_to(resolved_root).as_posix()
    base_dir = resolved_root if is_root_skill_md else source_path.parent
    for line_num, is_image, _label, raw_target in extract_markdown_links(text):
        target = normalize_link_target(raw_target)
        if not target or target.startswith(EXTERNAL_SCHEME_PREFIXES):
            continue
        if "\\" in target:
            errors.append(
                f"Link target '{raw_target}' in {rel_source}:{line_num} uses Windows-style backslashes."
            )
            continue
        if target.startswith("/") or WINDOWS_DRIVE_RE.match(target):
            errors.append(
                f"Link target '{raw_target}' in {rel_source}:{line_num} must be relative to the skill directory."
            )
            continue
        target_path = (base_dir / target).resolve()
        if not target_path.is_relative_to(resolved_root):
            errors.append(
                f"Link target '{raw_target}' in {rel_source}:{line_num} escapes the skill directory."
            )
            continue
        if not is_root_skill_md and not is_image and target.lower().endswith(".md") and target_path != skill_md_path:
            errors.append(
                f"Nested reference depth > 1 in {rel_source}:{line_num}: links to '{raw_target}'. Link all references directly from SKILL.md."
            )
            continue
        if not target_path.exists():
            errors.append(
                f"Broken link in {rel_source}:{line_num}: '{raw_target}' does not exist."
            )
            continue
        if is_root_skill_md and not is_image and target_path.is_file() and target_path.suffix.lower() == ".md":
            if target_path != skill_md_path:
                direct_ref_paths.add(target_path)


def collect_orphan_references(resolved_root, direct_ref_paths, warnings):
    seen_orphans = set()
    for folder_name in ("references", "reference"):
        ref_dir = resolved_root / folder_name
        if not ref_dir.is_dir():
            continue
        for candidate in sorted(ref_dir.rglob("*.md")):
            if any(part.startswith(".") for part in candidate.relative_to(resolved_root).parts):
                continue
            resolved_candidate = candidate.resolve()
            if resolved_candidate not in direct_ref_paths and resolved_candidate not in seen_orphans:
                seen_orphans.add(resolved_candidate)
                rel_orphan = candidate.relative_to(resolved_root).as_posix()
                warnings.append(
                    f"Orphan reference file '{rel_orphan}' is not directly referenced from SKILL.md."
                )

    for candidate in sorted(resolved_root.glob("*.md")):
        if candidate.name.startswith(".") or candidate.name in STANDARD_ROOT_DOC_NAMES:
            continue
        resolved_candidate = candidate.resolve()
        if resolved_candidate not in direct_ref_paths and resolved_candidate not in seen_orphans:
            seen_orphans.add(resolved_candidate)
            rel_orphan = candidate.relative_to(resolved_root).as_posix()
            warnings.append(
                f"Orphan reference file '{rel_orphan}' is not directly referenced from SKILL.md."
            )


def read_text_safely(file_path):
    try:
        return file_path.read_text(encoding="utf-8"), None
    except OSError as exc:
        return None, f"Cannot read '{file_path}': {exc.strerror or exc}"
    except UnicodeDecodeError as exc:
        return None, f"File '{file_path}' is not valid UTF-8: {exc}"


def validate_skill(skill_dir, allow_name_mismatch=False, strict=False):
    skill_path = Path(skill_dir)
    if not skill_path.exists():
        raise FileNotFoundError(f"Skill directory does not exist: {skill_dir}")
    if not skill_path.is_dir():
        raise NotADirectoryError(f"Skill path is not a directory: {skill_dir}")

    resolved_root = skill_path.resolve()
    skill_md_path = resolved_root / "SKILL.md"

    errors = []
    warnings = []
    skill_name = ""
    body_lines = 0
    body_approx_tokens = 0
    direct_ref_paths = set()
    script_paths = []

    scripts_dir = resolved_root / "scripts"
    if scripts_dir.is_dir():
        for candidate in sorted(scripts_dir.rglob("*")):
            if candidate.is_file() and "__pycache__" not in candidate.parts:
                script_paths.append(candidate)

    if not skill_md_path.is_file():
        errors.append(f"Missing required SKILL.md in '{resolved_root}'.")
    else:
        raw_skill_md, read_err = read_text_safely(skill_md_path)
        if read_err:
            errors.append(read_err)
        else:
            frontmatter, body_text, fm_errors = parse_frontmatter(raw_skill_md)
            errors.extend(fm_errors)
            body_stripped = body_text.strip("\n")
            body_lines = len(body_stripped.splitlines()) if body_stripped else 0
            body_approx_tokens = estimate_approx_tokens(body_text.strip())

            if body_lines > MAX_BODY_LINES:
                warnings.append(
                    f"SKILL.md body has {body_lines} lines (recommended <= {MAX_BODY_LINES}). Move detail to references/."
                )
            if body_approx_tokens > MAX_BODY_APPROX_TOKENS:
                warnings.append(
                    f"SKILL.md body is approximately {body_approx_tokens} tokens (recommended <= {MAX_BODY_APPROX_TOKENS})."
                )

            if frontmatter is not None:
                raw_name = frontmatter.get("name")
                if not isinstance(raw_name, str) or not raw_name.strip():
                    errors.append("Frontmatter 'name' field is required and must be non-empty.")
                else:
                    skill_name = raw_name.strip()
                    if len(skill_name) > MAX_NAME_LENGTH:
                        errors.append(
                            f"Frontmatter 'name' length ({len(skill_name)}) exceeds {MAX_NAME_LENGTH} characters."
                        )
                    if XML_TAG_RE.search(skill_name):
                        errors.append("Frontmatter 'name' must not contain XML tags.")
                    if not SKILL_NAME_RE.match(skill_name):
                        errors.append(
                            f"Frontmatter 'name' '{skill_name}' must use lowercase letters, digits, and single hyphens only."
                        )
                    if not allow_name_mismatch and skill_name != resolved_root.name:
                        errors.append(
                            f"Frontmatter 'name' '{skill_name}' does not match parent directory '{resolved_root.name}'."
                        )
                    if skill_name in VAGUE_SKILL_NAMES:
                        warnings.append(
                            f"Skill name '{skill_name}' is overly vague. Prefer a specific activity or domain name."
                        )

                raw_desc = frontmatter.get("description")
                if not isinstance(raw_desc, str) or not raw_desc.strip():
                    errors.append("Frontmatter 'description' field is required and must be non-empty.")
                else:
                    desc = raw_desc.strip()
                    if len(desc) > MAX_DESCRIPTION_LENGTH:
                        errors.append(
                            f"Frontmatter 'description' length ({len(desc)}) exceeds {MAX_DESCRIPTION_LENGTH} characters."
                        )
                    if XML_TAG_RE.search(desc):
                        errors.append("Frontmatter 'description' must not contain XML tags.")
                    desc_prose = strip_inline_code_spans(desc)
                    if is_primarily_latin(desc_prose):
                        pronoun_match = PRONOUN_RE.search(desc_prose)
                        if pronoun_match:
                            warnings.append(
                                f"Frontmatter 'description' uses first/second person ('{pronoun_match.group(0)}'). Write in third person."
                            )

                if "compatibility" in frontmatter:
                    compat = frontmatter["compatibility"]
                    if not isinstance(compat, str):
                        errors.append("Frontmatter 'compatibility' must be a string.")
                    elif len(compat) > MAX_COMPATIBILITY_LENGTH:
                        errors.append(
                            f"Frontmatter 'compatibility' length ({len(compat)}) exceeds {MAX_COMPATIBILITY_LENGTH} characters."
                        )

            check_windows_paths_and_dates(body_text, "SKILL.md", errors, warnings)
            validate_markdown_links(
                body_text,
                skill_md_path,
                resolved_root,
                skill_md_path,
                True,
                direct_ref_paths,
                errors,
            )
            collect_backtick_references(body_text, resolved_root, skill_md_path, direct_ref_paths)

    for ref_path in sorted(direct_ref_paths):
        rel_ref = ref_path.relative_to(resolved_root).as_posix()
        ref_text, ref_err = read_text_safely(ref_path)
        if ref_err:
            errors.append(ref_err)
            continue

        ref_line_count = len(ref_text.splitlines())
        if ref_line_count > REFERENCE_TOC_LINE_THRESHOLD and not has_toc_near_top(ref_text):
            warnings.append(
                f"Reference '{rel_ref}' has {ref_line_count} lines (> {REFERENCE_TOC_LINE_THRESHOLD}) without a table of contents in its first {TOC_SCAN_LINE_LIMIT} lines."
            )

        check_windows_paths_and_dates(ref_text, rel_ref, errors, warnings)
        validate_markdown_links(
            ref_text,
            ref_path,
            resolved_root,
            skill_md_path,
            False,
            direct_ref_paths,
            errors,
        )

    collect_orphan_references(resolved_root, direct_ref_paths, warnings)

    passed = len(errors) == 0 and (not strict or len(warnings) == 0)
    return {
        "status": "pass" if passed else "fail",
        "skill_dir": str(resolved_root),
        "skill_name": skill_name,
        "metrics": {
            "body_lines": body_lines,
            "body_approx_tokens": body_approx_tokens,
            "direct_references": len(direct_ref_paths),
            "bundled_scripts": len(script_paths),
            "error_count": len(errors),
            "warning_count": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
    }


def format_human_report(result):
    lines = [
        f"Status: {result['status'].upper()} | Skill: {result['skill_name'] or '<unknown>'} | Dir: {result['skill_dir']}",
        (
            "Metrics: "
            f"body_lines={result['metrics']['body_lines']}, "
            f"approx_tokens={result['metrics']['body_approx_tokens']}, "
            f"direct_references={result['metrics']['direct_references']}, "
            f"bundled_scripts={result['metrics']['bundled_scripts']}"
        ),
    ]
    if result["errors"]:
        lines.append(f"Errors ({len(result['errors'])}):")
        for err in result["errors"]:
            lines.append(f"  - {err}")
    if result["warnings"]:
        lines.append(f"Warnings ({len(result['warnings'])}):")
        for warn in result["warnings"]:
            lines.append(f"  - {warn}")
    if not result["errors"] and not result["warnings"]:
        lines.append("All checks passed with zero errors and zero warnings.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate an Agent Skill directory against open specification and authoring best practices."
    )
    parser.add_argument("skill_dir", help="Path to the skill directory containing SKILL.md")
    parser.add_argument("--json", action="store_true", help="Emit validation report as JSON")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as validation failures")
    parser.add_argument(
        "--allow-name-mismatch",
        action="store_true",
        help="Allow SKILL.md name to differ from the parent directory name",
    )
    args = parser.parse_args(argv)

    try:
        result = validate_skill(
            args.skill_dir,
            allow_name_mismatch=args.allow_name_mismatch,
            strict=args.strict,
        )
    except (FileNotFoundError, NotADirectoryError, PermissionError, OSError) as exc:
        if args.json:
            print(
                json.dumps(
                    {
                        "status": "fail",
                        "skill_dir": os.path.abspath(args.skill_dir),
                        "skill_name": "",
                        "metrics": {
                            "body_lines": 0,
                            "body_approx_tokens": 0,
                            "direct_references": 0,
                            "bundled_scripts": 0,
                            "error_count": 1,
                            "warning_count": 0,
                        },
                        "errors": [str(exc)],
                        "warnings": [],
                    },
                    indent=2,
                )
            )
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_human_report(result))

    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
