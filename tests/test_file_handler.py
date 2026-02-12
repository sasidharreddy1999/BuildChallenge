"""
Unit tests for the file handler module.

Covers all Testing — File I/O Operations checklist items:
- Reading valid files
- File not found / non-UTF8 errors
- Writing output and error files
- Path validation (fail fast)
- Overwrite behavior
"""

import os
import tempfile
import unittest

from src.file_handler import (
    validate_paths, read_input, write_report,
    write_error_log, FileValidationError
)


class TestValidatePaths(unittest.TestCase):
    """Tests for file path validation (fail fast)."""

    def setUp(self):
        """Create a temporary valid input file for testing."""
        self._temp_files = []
        self.input_file = self._create_temp_file(
            "ORD001|John|Laptop|2|999.99|2024-03-15\n"
        )
        self.output_path = os.path.join(tempfile.gettempdir(), "test_out.txt")
        self.error_path = os.path.join(tempfile.gettempdir(), "test_err.txt")

    def tearDown(self):
        """Clean up temporary files."""
        for path in self._temp_files:
            if os.path.exists(path):
                os.unlink(path)
        for path in [self.output_path, self.error_path]:
            if os.path.exists(path):
                os.unlink(path)

    def _create_temp_file(self, content, mode="w", encoding="utf-8",
                          suffix=".txt"):
        """Helper to create a temp file and track it for cleanup."""
        kwargs = {"mode": mode, "suffix": suffix, "delete": False}
        if "b" not in mode:
            kwargs["encoding"] = encoding
        f = tempfile.NamedTemporaryFile(**kwargs)
        f.write(content)
        f.close()
        self._temp_files.append(f.name)
        return f.name

    def test_valid_paths_accepted(self):
        """Valid input, output, and error paths are accepted."""
        # Should not raise
        validate_paths(self.input_file, self.output_path, self.error_path)

    def test_input_file_not_found(self):
        """Non-existent input file raises FileValidationError."""
        with self.assertRaises(FileValidationError) as ctx:
            validate_paths("/nonexistent/file.txt",
                           self.output_path, self.error_path)
        self.assertIn("not found", str(ctx.exception))

    def test_input_is_directory(self):
        """Directory path as input raises FileValidationError."""
        with self.assertRaises(FileValidationError) as ctx:
            validate_paths(tempfile.gettempdir(),
                           self.output_path, self.error_path)
        self.assertIn("not a file", str(ctx.exception))

    def test_output_dir_not_exists(self):
        """Non-existent output directory raises FileValidationError."""
        with self.assertRaises(FileValidationError) as ctx:
            validate_paths(self.input_file,
                           "/nonexistent/dir/output.txt", self.error_path)
        self.assertIn("does not exist", str(ctx.exception))

    def test_error_dir_not_exists(self):
        """Non-existent error file directory raises FileValidationError."""
        with self.assertRaises(FileValidationError) as ctx:
            validate_paths(self.input_file,
                           self.output_path, "/nonexistent/dir/errors.txt")
        self.assertIn("does not exist", str(ctx.exception))


class TestReadInput(unittest.TestCase):
    """Tests for reading input files."""

    def setUp(self):
        self._temp_files = []

    def tearDown(self):
        for path in self._temp_files:
            if os.path.exists(path):
                os.unlink(path)

    def _create_temp_file(self, content, mode="w", suffix=".txt"):
        kwargs = {"mode": mode, "suffix": suffix, "delete": False}
        if "b" not in mode:
            kwargs["encoding"] = "utf-8"
        f = tempfile.NamedTemporaryFile(**kwargs)
        f.write(content)
        f.close()
        self._temp_files.append(f.name)
        return f.name

    def test_read_valid_file(self):
        """Valid UTF-8 file is read with correct line numbers and content."""
        path = self._create_temp_file(
            "ORD001|John|Laptop|2|999.99|2024-03-15\n"
            "ORD002|Alice|Mouse|1|29.99|2024-03-16\n"
        )
        lines = list(read_input(path))
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0][0], 1)  # line number
        self.assertIn("ORD001", lines[0][1])
        self.assertEqual(lines[1][0], 2)

    def test_first_line_is_data(self):
        """First line is treated as data (line number 1), not header."""
        path = self._create_temp_file(
            "ORD001|John|Laptop|2|999.99|2024-03-15\n"
        )
        lines = list(read_input(path))
        self.assertEqual(lines[0][0], 1)
        self.assertIn("ORD001", lines[0][1])

    def test_read_empty_file(self):
        """Empty file yields no lines."""
        path = self._create_temp_file("")
        lines = list(read_input(path))
        self.assertEqual(len(lines), 0)

    def test_non_utf8_file(self):
        """Non-UTF8 file raises FileValidationError."""
        path = self._create_temp_file(
            b"ORD001|John|Laptop|2|999.99|2024-03-15\n"
            b"\x80\x81\x82 invalid bytes\n",
            mode="wb"
        )
        with self.assertRaises(FileValidationError) as ctx:
            list(read_input(path))
        self.assertIn("UTF-8", str(ctx.exception))

    def test_blank_lines_preserved(self):
        """Blank lines are yielded (caller handles skipping)."""
        path = self._create_temp_file(
            "line1\n\nline3\n"
        )
        lines = list(read_input(path))
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[1][1], "")  # blank line


class TestWriteReport(unittest.TestCase):
    """Tests for writing the output report file."""

    def setUp(self):
        self.output_path = os.path.join(tempfile.gettempdir(),
                                        "test_write_report.txt")

    def tearDown(self):
        if os.path.exists(self.output_path):
            os.unlink(self.output_path)

    def test_write_report(self):
        """Report content is written correctly to file."""
        content = "Test report\nLine 2\n"
        write_report(self.output_path, content)
        with open(self.output_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), content)

    def test_overwrite_existing_file(self):
        """Writing overwrites existing file content."""
        write_report(self.output_path, "First run\n")
        write_report(self.output_path, "Second run\n")
        with open(self.output_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), "Second run\n")


class TestWriteErrorLog(unittest.TestCase):
    """Tests for writing the error log file."""

    def setUp(self):
        self.error_path = os.path.join(tempfile.gettempdir(),
                                       "test_write_errors.txt")

    def tearDown(self):
        if os.path.exists(self.error_path):
            os.unlink(self.error_path)

    def test_write_error_log(self):
        """Error log content is written correctly to file."""
        content = "Error Log\nLine 3: bad data\n"
        write_error_log(self.error_path, content)
        with open(self.error_path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), content)


if __name__ == "__main__":
    unittest.main()
