"""
File handler module for the order processing application.

Handles all file I/O operations as defined in Assumption 2:
- Validate file paths before processing (fail fast)
- Read input file with UTF-8 strict encoding
- Write report output file (overwrite each run)
- Write error log file (overwrite each run)

All file operations use explicit error handling to provide
graceful error messages instead of raw stack traces.
"""

import os
import sys
from typing import Generator, List, Tuple


class FileValidationError(Exception):
    """
    Raised when file path validation fails during the fail-fast check.

    Contains a user-friendly error message describing which file path
    is invalid and why (not found, not readable, not writable, etc.).
    """
    pass


def validate_paths(input_path: str, output_path: str, error_path: str) -> None:
    """
    Validate all file paths before processing begins (fail fast).

    Per Assumption 2, all paths are checked upfront so that no
    processing is wasted if any path is invalid. Checks:
    - Input file exists and is readable
    - Output file directory exists and is writable
    - Error file directory exists and is writable

    Args:
        input_path: Path to the input orders file
        output_path: Path for the output report file
        error_path: Path for the error log file

    Raises:
        FileValidationError: If any path validation fails
    """
    # Check input file exists
    if not os.path.exists(input_path):
        raise FileValidationError(
            f"Input file not found: '{input_path}'"
        )

    # Check input file is a file (not a directory)
    if not os.path.isfile(input_path):
        raise FileValidationError(
            f"Input path is not a file: '{input_path}'"
        )

    # Check input file is readable
    if not os.access(input_path, os.R_OK):
        raise FileValidationError(
            f"Input file is not readable: '{input_path}'"
        )

    # Check output file path is writable
    _validate_writable_path(output_path, "Output")

    # Check error file path is writable
    _validate_writable_path(error_path, "Error")


def _validate_writable_path(file_path: str, label: str) -> None:
    """
    Validate that a file can be written to the given path.

    Checks that the parent directory exists and is writable. If the
    file already exists, checks that it is writable (for overwrite).

    Args:
        file_path: Path to validate for writing
        label: Human-readable label for error messages (e.g., "Output", "Error")

    Raises:
        FileValidationError: If the path cannot be written to
    """
    parent_dir = os.path.dirname(file_path) or "."

    if not os.path.exists(parent_dir):
        raise FileValidationError(
            f"{label} file directory does not exist: '{parent_dir}'"
        )

    if not os.path.isdir(parent_dir):
        raise FileValidationError(
            f"{label} file parent path is not a directory: '{parent_dir}'"
        )

    if not os.access(parent_dir, os.W_OK):
        raise FileValidationError(
            f"{label} file directory is not writable: '{parent_dir}'"
        )

    # If file already exists, check it's writable (for overwrite)
    if os.path.exists(file_path) and not os.access(file_path, os.W_OK):
        raise FileValidationError(
            f"{label} file exists but is not writable: '{file_path}'"
        )


def read_input(input_path: str) -> Generator[Tuple[int, str], None, None]:
    """
    Read the input file and yield (line_number, line) tuples.

    Per Assumption 2:
    - Uses UTF-8 strict encoding (non-UTF8 raises an error)
    - No header row — first line is data (line_number starts at 1)
    - Blank lines are yielded as-is (caller decides to skip them)
    - Lines are stripped of trailing newline/carriage return only

    Args:
        input_path: Path to the input orders file

    Yields:
        Tuples of (line_number, line_content) where line_number is
        1-based and line_content has trailing newlines stripped

    Raises:
        FileValidationError: If the file cannot be read or has
            encoding issues
    """
    try:
        with open(input_path, "r", encoding="utf-8", errors="strict") as f:
            for line_number, line in enumerate(f, start=1):
                # Strip trailing newline/carriage return only
                # Leading whitespace is preserved (field trimming
                # happens in the parser)
                yield (line_number, line.rstrip("\n\r"))
    except UnicodeDecodeError as e:
        raise FileValidationError(
            f"Input file is not valid UTF-8 encoding: '{input_path}' - {e}"
        )
    except PermissionError:
        raise FileValidationError(
            f"Permission denied reading input file: '{input_path}'"
        )
    except OSError as e:
        raise FileValidationError(
            f"Error reading input file: '{input_path}' - {e}"
        )


def write_report(output_path: str, report_content: str) -> None:
    """
    Write the formatted report to the output file.

    Per Assumption 2, the output file is overwritten each run.
    Uses UTF-8 encoding for consistency.

    Args:
        output_path: Path for the output report file
        report_content: Complete formatted report string

    Raises:
        FileValidationError: If the file cannot be written
    """
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report_content)
    except PermissionError:
        raise FileValidationError(
            f"Permission denied writing output file: '{output_path}'"
        )
    except OSError as e:
        raise FileValidationError(
            f"Error writing output file: '{output_path}' - {e}"
        )


def write_error_log(error_path: str, error_content: str) -> None:
    """
    Write the error log to the error file.

    Per Assumption 10, the error file is overwritten each run and
    is created even if no errors occurred (header only).

    Args:
        error_path: Path for the error log file
        error_content: Complete formatted error log string

    Raises:
        FileValidationError: If the file cannot be written
    """
    try:
        with open(error_path, "w", encoding="utf-8") as f:
            f.write(error_content)
    except PermissionError:
        raise FileValidationError(
            f"Permission denied writing error file: '{error_path}'"
        )
    except OSError as e:
        raise FileValidationError(
            f"Error writing error file: '{error_path}' - {e}"
        )
