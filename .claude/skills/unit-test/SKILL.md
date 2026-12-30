---
name: unit-test
description: This skill should be used when creating, running, or verifying Python unit tests. Use this skill when the user asks to run tests, create test files, or ensure code has corresponding unit tests that pass.
---

# Unit Test

本 skill 自包含。完整测试约定见 [references/testing-guide.md](references/testing-guide.md)。

## Overview

This skill provides guidance for creating and running Python unit tests following the project's testing conventions. Each Python module should have a corresponding test file in the same directory.

## Testing Conventions

### File Naming Rule

For every Python source file `name.py`, there must be a corresponding test file `test_name.py` in the same directory:

```
module/
├── calculator.py
├── test_calculator.py    # Test file for calculator.py
├── utils.py
└── test_utils.py         # Test file for utils.py
```

### Test Environment

The project uses a dedicated virtual environment for running tests. Always activate the environment before running tests:

```bash
source ~/agent_venv/bin/activate
```

## Workflow

### 1. Running Tests

To run unit tests for a specific file or module:

```bash
# Activate the virtual environment first
source ~/agent_venv/bin/activate

# Run tests for a specific test file
pytest path/to/test_name.py -v

# Run all tests in a directory
pytest path/to/module/ -v

# Run all unit tests (excludes integration + slow by default)
pytest back_end/ -v
```

### 2. Creating Test Files

When a Python file `name.py` is created or modified, ensure a corresponding `test_name.py` exists in the same directory with appropriate test cases.

Test file structure:

```python
# test_name.py
import pytest
from name import function_to_test, ClassToTest

class TestFunctionToTest:
    def test_normal_case(self):
        # Test normal input
        result = function_to_test(valid_input)
        assert result == expected_output

    def test_edge_case(self):
        # Test edge cases
        result = function_to_test(edge_input)
        assert result == expected_edge_output

    def test_error_handling(self):
        # Test error conditions
        with pytest.raises(ExpectedException):
            function_to_test(invalid_input)
```

### 3. Verifying Tests Pass

After creating or modifying code, always run the corresponding tests to ensure they pass:

```bash
source ~/agent_venv/bin/activate
pytest path/to/test_name.py -v
```

All tests must pass before considering the task complete.

## Quick Reference

| Action | Command |
|--------|---------|
| Activate environment | `source ~/agent_venv/bin/activate` |
| Run single test file | `pytest path/to/test_name.py -v` |
| Run all tests in directory | `pytest path/to/module/ -v` |
| Run with coverage | `pytest --cov=module_name -v` |
| Run specific test | `pytest path/to/test_name.py::TestClass::test_method -v` |

## Scripts

### scripts/run_tests.py

A helper script to run tests with the correct environment activated. Use this script when running tests for specific files or modules.
