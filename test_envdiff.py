"""Tests for envdiff."""

import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
from envdiff import parse_env, diff_envs, mask, run


def write_env(content, suffix=".env"):
    """Write content to a temp file and return its path."""
    f = tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False)
    f.write(textwrap.dedent(content))
    f.close()
    return f.name


class TestParseEnv(unittest.TestCase):
    def test_basic_key_value(self):
        path = write_env("FOO=bar\nBAZ=qux\n")
        try:
            result = parse_env(path)
            self.assertEqual(result, {"FOO": "bar", "BAZ": "qux"})
        finally:
            os.unlink(path)

    def test_skips_comments(self):
        path = write_env("# comment\nFOO=bar\n# another\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "bar"})
        finally:
            os.unlink(path)

    def test_skips_blank_lines(self):
        path = write_env("\n\nFOO=bar\n\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "bar"})
        finally:
            os.unlink(path)

    def test_strips_double_quotes(self):
        path = write_env('FOO="hello world"\n')
        try:
            self.assertEqual(parse_env(path), {"FOO": "hello world"})
        finally:
            os.unlink(path)

    def test_strips_single_quotes(self):
        path = write_env("FOO='hello world'\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "hello world"})
        finally:
            os.unlink(path)

    def test_value_with_equals(self):
        path = write_env("DATABASE_URL=postgres://user:pass@host/db?sslmode=require\n")
        try:
            result = parse_env(path)
            self.assertEqual(result["DATABASE_URL"], "postgres://user:pass@host/db?sslmode=require")
        finally:
            os.unlink(path)

    def test_empty_value(self):
        path = write_env("FOO=\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": ""})
        finally:
            os.unlink(path)

    def test_key_with_spaces_around_equals(self):
        path = write_env("FOO = bar\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "bar"})
        finally:
            os.unlink(path)

    def test_skips_lines_without_equals(self):
        path = write_env("NOEQUALS\nFOO=bar\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "bar"})
        finally:
            os.unlink(path)

    def test_empty_file(self):
        path = write_env("")
        try:
            self.assertEqual(parse_env(path), {})
        finally:
            os.unlink(path)

    def test_only_comments(self):
        path = write_env("# comment only\n# another\n")
        try:
            self.assertEqual(parse_env(path), {})
        finally:
            os.unlink(path)

    def test_last_value_wins_duplicate_key(self):
        path = write_env("FOO=first\nFOO=second\n")
        try:
            self.assertEqual(parse_env(path), {"FOO": "second"})
        finally:
            os.unlink(path)

    def test_no_trailing_newline(self):
        path = write_env("FOO=bar")
        try:
            self.assertEqual(parse_env(path), {"FOO": "bar"})
        finally:
            os.unlink(path)

    def test_export_prefix_not_stripped(self):
        # We don't strip 'export' prefix — key is stored as-is
        path = write_env("export FOO=bar\n")
        try:
            result = parse_env(path)
            # key includes 'export ' as written (no special handling)
            self.assertIn("export FOO", result)
        finally:
            os.unlink(path)


class TestMask(unittest.TestCase):
    def test_empty_string(self):
        self.assertEqual(mask(""), "(empty)")

    def test_short_value(self):
        self.assertEqual(mask("abc"), "***")

    def test_four_chars(self):
        self.assertEqual(mask("abcd"), "***")

    def test_five_chars(self):
        self.assertEqual(mask("abcde"), "***(5 chars)")

    def test_long_value(self):
        result = mask("a" * 32)
        self.assertEqual(result, "***(32 chars)")

    def test_single_char(self):
        self.assertEqual(mask("x"), "***")


class TestDiffEnvs(unittest.TestCase):
    def test_no_diff(self):
        a = {"FOO": "bar", "BAZ": "qux"}
        b = {"FOO": "bar", "BAZ": "qux"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, [])
        self.assertEqual(removed, [])
        self.assertEqual(changed, [])

    def test_added(self):
        a = {"FOO": "bar"}
        b = {"FOO": "bar", "NEW": "val"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, ["NEW"])
        self.assertEqual(removed, [])
        self.assertEqual(changed, [])

    def test_removed(self):
        a = {"FOO": "bar", "OLD": "val"}
        b = {"FOO": "bar"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, [])
        self.assertEqual(removed, ["OLD"])
        self.assertEqual(changed, [])

    def test_changed(self):
        a = {"FOO": "before"}
        b = {"FOO": "after"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, [])
        self.assertEqual(removed, [])
        self.assertEqual(changed, ["FOO"])

    def test_all_three(self):
        a = {"KEEP": "same", "GONE": "old", "CHANGE": "before"}
        b = {"KEEP": "same", "NEW": "added", "CHANGE": "after"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, ["NEW"])
        self.assertEqual(removed, ["GONE"])
        self.assertEqual(changed, ["CHANGE"])

    def test_empty_both(self):
        added, removed, changed = diff_envs({}, {})
        self.assertEqual(added, [])
        self.assertEqual(removed, [])
        self.assertEqual(changed, [])

    def test_sorted_output(self):
        a = {"Z": "1", "A": "1", "M": "1"}
        b = {"Z": "2", "A": "2", "M": "2"}
        _, _, changed = diff_envs(a, b)
        self.assertEqual(changed, ["A", "M", "Z"])

    def test_same_value_not_changed(self):
        a = {"FOO": "same"}
        b = {"FOO": "same"}
        _, _, changed = diff_envs(a, b)
        self.assertEqual(changed, [])

    def test_empty_vs_nonempty(self):
        added, removed, changed = diff_envs({}, {"FOO": "bar"})
        self.assertEqual(added, ["FOO"])
        self.assertEqual(removed, [])

    def test_nonempty_vs_empty(self):
        added, removed, changed = diff_envs({"FOO": "bar"}, {})
        self.assertEqual(added, [])
        self.assertEqual(removed, ["FOO"])


class TestRunCLI(unittest.TestCase):
    def setUp(self):
        self.base = write_env("KEEP=same\nOLD=gone\nCHANGED=before\n")
        self.new = write_env("KEEP=same\nNEW=added\nCHANGED=after\n")
        self.identical = write_env("KEEP=same\n")
        self.identical2 = write_env("KEEP=same\n")

    def tearDown(self):
        for p in (self.base, self.new, self.identical, self.identical2):
            try:
                os.unlink(p)
            except FileNotFoundError:
                pass

    def test_no_diff_returns_0(self):
        code = run([self.identical, self.identical2, "--no-color"])
        self.assertEqual(code, 0)

    def test_has_diff_returns_1(self):
        code = run([self.base, self.new, "--no-color"])
        self.assertEqual(code, 1)

    def test_missing_file_a_returns_2(self):
        code = run(["/nonexistent/file.env", self.new, "--no-color"])
        self.assertEqual(code, 2)

    def test_missing_file_b_returns_2(self):
        code = run([self.base, "/nonexistent/file.env", "--no-color"])
        self.assertEqual(code, 2)

    def test_quiet_no_diff_returns_0(self):
        code = run([self.identical, self.identical2, "--quiet"])
        self.assertEqual(code, 0)

    def test_quiet_has_diff_returns_1(self):
        code = run([self.base, self.new, "--quiet"])
        self.assertEqual(code, 1)

    def test_output_no_diff(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.identical, self.identical2, "--no-color"])
            out = mock_out.getvalue()
        self.assertIn("No differences", out)

    def test_output_shows_added_key(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--no-color"])
            out = mock_out.getvalue()
        self.assertIn("NEW", out)
        self.assertIn("Added", out)

    def test_output_shows_removed_key(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--no-color"])
            out = mock_out.getvalue()
        self.assertIn("OLD", out)
        self.assertIn("Removed", out)

    def test_output_shows_changed_key(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--no-color"])
            out = mock_out.getvalue()
        self.assertIn("CHANGED", out)
        self.assertIn("Changed", out)

    def test_values_masked_in_output(self):
        import io
        # Use a file with a known value and verify raw value never appears
        path = write_env("SECRET=supersecretvalue\n")
        path2 = write_env("SECRET=differentsecret\n")
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path, path2, "--no-color"])
                out = mock_out.getvalue()
            self.assertNotIn("supersecretvalue", out)
            self.assertNotIn("differentsecret", out)
            self.assertIn("***", out)
        finally:
            os.unlink(path)
            os.unlink(path2)

    def test_summary_flag(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--summary", "--no-color"])
            out = mock_out.getvalue().strip()
        # Should be a single line with +N/-N/~N counts
        self.assertIn("+1", out)
        self.assertIn("-1", out)
        self.assertIn("~1", out)

    def test_summary_no_diff(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.identical, self.identical2, "--summary", "--no-color"])
            out = mock_out.getvalue().strip()
        self.assertEqual(out, "No differences.")

    def test_quiet_flag_short(self):
        code = run([self.base, self.new, "-q"])
        self.assertEqual(code, 1)

    def test_summary_flag_short(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "-s", "--no-color"])
            out = mock_out.getvalue().strip()
        self.assertIn("+", out)

    def test_total_count_in_output(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--no-color"])
            out = mock_out.getvalue()
        self.assertIn("3 difference", out)

    def test_singular_difference(self):
        path_a = write_env("FOO=bar\n")
        path_b = write_env("FOO=baz\n")
        import io
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path_a, path_b, "--no-color"])
                out = mock_out.getvalue()
            self.assertIn("1 difference.", out)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_only_added(self):
        path_a = write_env("FOO=bar\n")
        path_b = write_env("FOO=bar\nNEW=val\n")
        import io
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path_a, path_b, "--no-color"])
                out = mock_out.getvalue()
            self.assertIn("Added", out)
            self.assertNotIn("Removed", out)
            self.assertNotIn("Changed", out)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_only_removed(self):
        path_a = write_env("FOO=bar\nOLD=val\n")
        path_b = write_env("FOO=bar\n")
        import io
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path_a, path_b, "--no-color"])
                out = mock_out.getvalue()
            self.assertIn("Removed", out)
            self.assertNotIn("Added", out)
            self.assertNotIn("Changed", out)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_output_file_labels(self):
        import io
        with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
            run([self.base, self.new, "--no-color"])
            out = mock_out.getvalue()
        # File paths should appear in output header
        self.assertIn("→", out)

    def test_mask_length_shown_in_changed(self):
        path_a = write_env("SECRET=abcdefghij\n")  # 10 chars
        path_b = write_env("SECRET=abcdefghijklmno\n")  # 15 chars
        import io
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path_a, path_b, "--no-color"])
                out = mock_out.getvalue()
            self.assertIn("10 chars", out)
            self.assertIn("15 chars", out)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_directory_path_returns_2(self):
        import tempfile
        d = tempfile.mkdtemp()
        try:
            path = write_env("FOO=bar\n")
            code = run([d, path, "--no-color"])
            self.assertEqual(code, 2)
        finally:
            os.rmdir(d)
            os.unlink(path)

    def test_large_env_file(self):
        lines_a = "\n".join(f"KEY_{i}=value_{i}" for i in range(200))
        lines_b = "\n".join(f"KEY_{i}=value_{i}" for i in range(100, 300))
        path_a = write_env(lines_a)
        path_b = write_env(lines_b)
        try:
            code = run([path_a, path_b, "--no-color"])
            self.assertEqual(code, 1)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_quoted_value_not_shown(self):
        path_a = write_env('SECRET="mysecretkey"\n')
        path_b = write_env('SECRET="differentkey"\n')
        import io
        try:
            with patch("sys.stdout", new_callable=io.StringIO) as mock_out:
                run([path_a, path_b, "--no-color"])
                out = mock_out.getvalue()
            self.assertNotIn("mysecretkey", out)
            self.assertNotIn("differentkey", out)
        finally:
            os.unlink(path_a)
            os.unlink(path_b)

    def test_missing_both_files_returns_2(self):
        code = run(["/no/such/file.env", "/also/no.env", "--no-color"])
        self.assertEqual(code, 2)


class TestEdgeCases(unittest.TestCase):
    def test_env_with_url_value(self):
        path = write_env("DATABASE_URL=postgres://user:pass@localhost:5432/mydb\n")
        try:
            result = parse_env(path)
            self.assertIn("DATABASE_URL", result)
            self.assertIn("postgres://", result["DATABASE_URL"])
        finally:
            os.unlink(path)

    def test_env_with_base64_value(self):
        path = write_env("JWT_SECRET=eyJhbGciOiJIUzI1NiJ9.base64data.signature\n")
        try:
            result = parse_env(path)
            self.assertIn("JWT_SECRET", result)
        finally:
            os.unlink(path)

    def test_env_with_inline_comment_treated_as_value(self):
        # We don't strip inline comments — value includes them
        path = write_env("FOO=bar # inline comment\n")
        try:
            result = parse_env(path)
            self.assertIn("FOO", result)
            # Value includes the comment text (we don't parse inline comments)
            self.assertIn("bar", result["FOO"])
        finally:
            os.unlink(path)

    def test_diff_same_keys_different_order(self):
        a = {"B": "1", "A": "1"}
        b = {"A": "1", "B": "1"}
        added, removed, changed = diff_envs(a, b)
        self.assertEqual(added, [])
        self.assertEqual(removed, [])
        self.assertEqual(changed, [])

    def test_mask_exactly_four(self):
        self.assertEqual(mask("1234"), "***")

    def test_mask_five(self):
        self.assertEqual(mask("12345"), "***(5 chars)")


if __name__ == "__main__":
    unittest.main()
