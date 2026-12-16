import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_skill as vs


class ValidateSkillTests(unittest.TestCase):
    def create_skill_dir(self, parent, folder_name, skill_md_content, extra_files=None):
        skill_dir = Path(parent) / folder_name
        skill_dir.mkdir(parents=True, exist_ok=True)
        (skill_dir / "SKILL.md").write_text(skill_md_content, encoding="utf-8")
        if extra_files:
            for rel_path, content in extra_files.items():
                target = skill_dir / rel_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
        return skill_dir

    def test_minimal_valid_skill_passes_strict(self):
        content = (
            "---\n"
            "name: analyzing-logs\n"
            "description: Parses structured application logs and highlights failure spikes. Use when diagnosing runtime errors or inspecting log exports.\n"
            "---\n\n"
            "# Log Analysis\n\n"
            "Inspect errors sequentially.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "analyzing-logs", content)
            result = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["errors"], [])
            self.assertEqual(result["warnings"], [])

    def test_multifile_skill_with_multiline_description_and_toc(self):
        long_ref = "# Reference\n\n## Contents\n- [Details](#details)\n\n## Details\n" + ("\n".join(["Line item."] * 110))
        content = (
            "---\n"
            "name: processing-invoices\n"
            "description: >-\n"
            "  Extracts line items from PDF invoices and validates totals.\n"
            "  Use when reconciling vendor bills or exporting billing CSVs.\n"
            "---\n\n"
            "# Invoice Processing\n\n"
            "Read [references/schema.md](references/schema.md) when mapping fields.\n"
            "Run `python3 scripts/check.py` to validate output.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "processing-invoices",
                content,
                extra_files={
                    "references/schema.md": long_ref,
                    "scripts/check.py": "print('ok')\n",
                },
            )
            result = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["metrics"]["direct_references"], 1)
            self.assertEqual(result["metrics"]["bundled_scripts"], 1)

    def test_invalid_name_cases(self):
        bad_names = [
            "BadName",
            "bad_name",
            "-leading",
            "trailing-",
            "double--hyphen",
            "a" * 65,
            "bad<tag>name",
        ]
        for bad_name in bad_names:
            content = (
                f"---\nname: {bad_name}\n"
                "description: Validates configurations. Use when auditing YAML files.\n"
                "---\n\n# Body\n"
            )
            with tempfile.TemporaryDirectory() as tmp:
                folder = "valid-folder" if "<" in bad_name else bad_name
                skill_dir = self.create_skill_dir(tmp, folder, content)
                result = vs.validate_skill(skill_dir, allow_name_mismatch=True)
                self.assertEqual(result["status"], "fail", f"Expected failure for {bad_name}")
                self.assertTrue(len(result["errors"]) >= 1)

    def test_name_directory_mismatch_and_override(self):
        content = (
            "---\nname: target-skill\n"
            "description: Generates release notes from commits. Use when preparing releases.\n"
            "---\n\n# Notes\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "different-folder", content)
            failed = vs.validate_skill(skill_dir, allow_name_mismatch=False)
            self.assertEqual(failed["status"], "fail")
            self.assertTrue(any("does not match parent directory" in e for e in failed["errors"]))

            passed = vs.validate_skill(skill_dir, allow_name_mismatch=True, strict=True)
            self.assertEqual(passed["status"], "pass")

    def test_description_errors_and_english_pronoun_warning(self):
        too_long = "Provides workflow rules. Use when testing long descriptions. " + ("x" * 1000)
        xml_desc = "Extracts <script>tags</script> from files. Use when cleaning HTML."
        first_person = "I can help you audit SQL schemas when queries slow down."

        cases = [
            ("---\nname: test-skill\n---\n\n# Body\n", "error", "required"),
            ("---\nname: test-skill\ndescription: \"\"\n---\n\n# Body\n", "error", "required"),
            (f"---\nname: test-skill\ndescription: {too_long}\n---\n\n# Body\n", "error", "exceeds"),
            (f"---\nname: test-skill\ndescription: {xml_desc}\n---\n\n# Body\n", "error", "XML tags"),
            (f"---\nname: test-skill\ndescription: {first_person}\n---\n\n# Body\n", "warning", "third person"),
        ]
        for content, kind, expected_substr in cases:
            with tempfile.TemporaryDirectory() as tmp:
                skill_dir = self.create_skill_dir(tmp, "test-skill", content)
                result = vs.validate_skill(skill_dir)
                bucket = result["errors"] if kind == "error" else result["warnings"]
                self.assertTrue(
                    any(expected_substr in msg for msg in bucket),
                    f"Expected {expected_substr!r} in {kind}s, got {bucket}",
                )

    def test_compatibility_length_limit(self):
        content = (
            "---\nname: test-skill\n"
            "description: Checks environment compatibility. Use when verifying containers.\n"
            f"compatibility: {'a' * 501}\n"
            "---\n\n# Body\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "test-skill", content)
            result = vs.validate_skill(skill_dir)
            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("compatibility" in e for e in result["errors"]))

    def test_body_over_500_lines_triggers_warning(self):
        body = "\n".join(["Step line."] * 505)
        content = (
            "---\nname: long-skill\n"
            "description: Validates long workflows. Use when testing line budgets.\n"
            "---\n\n"
            + body
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "long-skill", content)
            non_strict = vs.validate_skill(skill_dir, strict=False)
            self.assertEqual(non_strict["status"], "pass")
            self.assertTrue(any("505 lines" in w for w in non_strict["warnings"]))

            strict_res = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(strict_res["status"], "fail")

    def test_broken_link_and_path_traversal(self):
        content = (
            "---\nname: link-skill\n"
            "description: Validates links in docs. Use when checking documentation.\n"
            "---\n\n"
            "See [missing](references/missing.md) and [outside](../outside.md).\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "outside.md").write_text("# Outside\n", encoding="utf-8")
            skill_dir = self.create_skill_dir(tmp, "link-skill", content)
            result = vs.validate_skill(skill_dir)
            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("Broken link" in e for e in result["errors"]))
            self.assertTrue(any("escapes the skill directory" in e for e in result["errors"]))

    def test_nested_reference_depth_and_fenced_code_exemption(self):
        content = (
            "---\nname: nested-skill\n"
            "description: Checks reference nesting. Use when auditing references.\n"
            "---\n\n"
            "See [references/a.md](references/a.md) and [references/ok.md](references/ok.md).\n"
        )
        nested_a = "# A\n\nSee [b.md](b.md) for details.\n"
        fenced_ok = (
            "# OK\n\n"
            "```markdown\n"
            "See [example.md](example.md) inside code fence.\n"
            "```\n\n"
            "Inline example `[inline.md](inline.md)` should also be ignored.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "nested-skill",
                content,
                extra_files={
                    "references/a.md": nested_a,
                    "references/b.md": "# B\n",
                    "references/ok.md": fenced_ok,
                },
            )
            result = vs.validate_skill(skill_dir)
            self.assertEqual(result["status"], "fail")
            nested_errors = [e for e in result["errors"] if "Nested reference depth > 1" in e]
            self.assertEqual(len(nested_errors), 1)
            self.assertIn("references/a.md", nested_errors[0])

    def test_long_reference_without_toc_and_orphan_reference(self):
        content = (
            "---\nname: toc-skill\n"
            "description: Validates reference TOCs. Use when checking reference structure.\n"
            "---\n\n"
            "See [references/long.md](references/long.md).\n"
        )
        long_no_toc = "# Long Guide\n\n" + ("\n".join(["Paragraph line."] * 110))
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "toc-skill",
                content,
                extra_files={
                    "references/long.md": long_no_toc,
                    "references/unused.md": "# Unused\n",
                },
            )
            result = vs.validate_skill(skill_dir)
            self.assertTrue(any("without a table of contents" in w for w in result["warnings"]))
            self.assertTrue(any("Orphan reference file" in w for w in result["warnings"]))

    def test_windows_backslash_paths_fail(self):
        content = (
            "---\nname: win-skill\n"
            "description: Checks path portability. Use when reviewing scripts.\n"
            "---\n\n"
            "Run `scripts\\helper.py` and read `reference\\guide.md`.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "win-skill", content)
            result = vs.validate_skill(skill_dir)
            self.assertEqual(result["status"], "fail")
            backslash_errors = [e for e in result["errors"] if "Windows-style backslash" in e]
            self.assertEqual(len(backslash_errors), 2)

    def test_date_gated_prose_vs_legacy_section(self):
        warn_content = (
            "---\nname: date-skill\n"
            "description: Handles API versions. Use when migrating API clients.\n"
            "---\n\n"
            "## Main flow\n\n"
            "Before August 2025, use the legacy endpoint.\n"
        )
        legacy_ok_content = (
            "---\nname: date-skill\n"
            "description: Handles API versions. Use when migrating API clients.\n"
            "---\n\n"
            "## Legacy patterns\n\n"
            "Before August 2025, clients called v1.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            dir_warn = self.create_skill_dir(tmp, "date-skill", warn_content)
            res_warn = vs.validate_skill(dir_warn)
            self.assertTrue(any("Time-sensitive date-gated prose" in w for w in res_warn["warnings"]))

        with tempfile.TemporaryDirectory() as tmp:
            dir_ok = self.create_skill_dir(tmp, "date-skill", legacy_ok_content)
            res_ok = vs.validate_skill(dir_ok, strict=True)
            self.assertEqual(res_ok["status"], "pass")

    def test_chinese_skill_passes_strict_with_cjk_token_estimate(self):
        body_prose = "依序查核專案配置與相依套件，先備份再執行遷移。"
        long_zh_ref = "# 指南\n\n## 目錄\n- 流程\n\n" + ("\n".join(["條目說明。"] * 110))
        content = (
            "---\n"
            "name: zh-skill\n"
            "description: 檢查資料庫結構並產生遷移計畫，適用於修改資料表或驗證索引。\n"
            "---\n\n"
            f"# 資料庫遷移指南\n\n{body_prose}\n\n"
            "請先參閱 [references/指南.md](references/指南.md)。\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "zh-skill",
                content,
                extra_files={"references/指南.md": long_zh_ref},
            )
            result = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(result["status"], "pass", f"Errors: {result['errors']} Warnings: {result['warnings']}")
            self.assertGreaterEqual(result["metrics"]["body_approx_tokens"], len(body_prose))

    def test_japanese_skill_with_singular_reference_dir_passes_strict(self):
        long_ja_ref = "# 詳細ガイド\n\n## 目次\n- 手順\n\n" + ("\n".join(["確認項目。"] * 110))
        content = (
            "---\n"
            "name: ja-skill\n"
            "description: 設定ファイルの整合性を検証し、異常を報告する。\n"
            "---\n\n"
            "# 設定検証\n\n"
            "詳細は [reference/詳細.md](reference/詳細.md) を参照する。\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "ja-skill",
                content,
                extra_files={"reference/詳細.md": long_ja_ref},
            )
            result = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(result["status"], "pass", f"Errors: {result['errors']} Warnings: {result['warnings']}")
            self.assertEqual(result["metrics"]["direct_references"], 1)

    def test_backtick_reference_discovery_and_nested_detection(self):
        clean_skill = (
            "---\nname: backtick-skill\n"
            "description: Guides workflow steps using backticked references. Use when testing path discovery.\n"
            "---\n\n"
            "# Workflow\n\n"
            "Read `references/guide.md` before starting.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "backtick-skill",
                clean_skill,
                extra_files={"references/guide.md": "# Guide\n\nShort reference.\n"},
            )
            passed = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(passed["status"], "pass")
            self.assertEqual(passed["metrics"]["direct_references"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "backtick-skill",
                clean_skill,
                extra_files={
                    "references/guide.md": "# Guide\n\nSee [deep.md](deep.md).\n",
                    "references/deep.md": "# Deep\n",
                },
            )
            failed = vs.validate_skill(skill_dir)
            self.assertEqual(failed["status"], "fail")
            self.assertTrue(any("Nested reference depth > 1" in e for e in failed["errors"]))

    def test_orphan_detection_singular_reference_and_root_md(self):
        content = (
            "---\nname: orphan-skill\n"
            "description: Checks orphan detection across standard and non-standard locations.\n"
            "---\n\n# Root\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(
                tmp,
                "orphan-skill",
                content,
                extra_files={
                    "reference/unlinked.md": "# Unlinked\n",
                    "EXTRA.md": "# Extra\n",
                    "README.md": "# Readme\n",
                    "CHANGELOG.md": "# Changelog\n",
                    "CONTRIBUTING.md": "# Contributing\n",
                },
            )
            result = vs.validate_skill(skill_dir)
            orphan_warnings = [w for w in result["warnings"] if "Orphan reference file" in w]
            self.assertEqual(len(orphan_warnings), 2)
            self.assertTrue(any("reference/unlinked.md" in w for w in orphan_warnings))
            self.assertTrue(any("EXTRA.md" in w for w in orphan_warnings))

    def test_english_heuristics_auto_skip_on_cjk_description(self):
        content = (
            "---\nname: mixed-cjk\n"
            "description: 依據 `I/O` 與 `API` 設定產出報表，並檢核欄位格式是否齊備。\n"
            "---\n\n# 報表檢核\n\n依循設定檔處理輸出。\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = self.create_skill_dir(tmp, "mixed-cjk", content)
            result = vs.validate_skill(skill_dir, strict=True)
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["warnings"], [])

    def test_missing_inputs_and_malformed_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir = Path(tmp) / "does-not-exist"
            with self.assertRaises(FileNotFoundError):
                vs.validate_skill(missing_dir)

            no_skill_md = Path(tmp) / "empty-skill"
            no_skill_md.mkdir()
            res_missing_md = vs.validate_skill(no_skill_md)
            self.assertEqual(res_missing_md["status"], "fail")
            self.assertTrue(any("Missing required SKILL.md" in e for e in res_missing_md["errors"]))

            unclosed_dir = self.create_skill_dir(tmp, "broken-fm", "---\nname: broken-fm\n# No closing\n")
            res_unclosed = vs.validate_skill(unclosed_dir)
            self.assertEqual(res_unclosed["status"], "fail")
            self.assertTrue(any("Unclosed YAML frontmatter" in e for e in res_unclosed["errors"]))

    def test_cli_json_strict_and_missing_path_exit_codes(self):
        script_path = REPO_ROOT / "scripts" / "validate_skill.py"
        with tempfile.TemporaryDirectory() as tmp:
            content = (
                "---\nname: helper\n"
                "description: Helps with files when organizing workspaces.\n"
                "---\n\n# Helper\n"
            )
            skill_dir = self.create_skill_dir(tmp, "helper", content)

            non_strict = subprocess.run(
                [sys.executable, "-B", str(script_path), str(skill_dir), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(non_strict.returncode, 0)
            payload = json.loads(non_strict.stdout)
            self.assertEqual(payload["status"], "pass")
            self.assertGreaterEqual(payload["metrics"]["warning_count"], 1)

            strict_proc = subprocess.run(
                [sys.executable, "-B", str(script_path), str(skill_dir), "--strict", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(strict_proc.returncode, 1)
            strict_payload = json.loads(strict_proc.stdout)
            self.assertEqual(strict_payload["status"], "fail")

            missing_proc = subprocess.run(
                [sys.executable, "-B", str(script_path), str(Path(tmp) / "absent"), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(missing_proc.returncode, 2)
            missing_payload = json.loads(missing_proc.stdout)
            self.assertEqual(missing_payload["status"], "fail")

    def test_self_validation_passes_strict(self):
        result = vs.validate_skill(REPO_ROOT, strict=True)
        self.assertEqual(result["status"], "pass", f"Errors: {result['errors']} Warnings: {result['warnings']}")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])


if __name__ == "__main__":
    unittest.main()
