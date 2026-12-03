# SYN-YOUSSEF-001

Arabic Document Summarization – Validation Toolkit

This project contains a set of Python tools for checking the requirements of an Arabic document summarization project.

It can read Arabic PDF and TXT files, run validation checks, and test the project using sample documents. Everything can be run locally without making any live API requests.

## Features

- Check project requirements and validation rules.
- Read Arabic PDF and TXT files.
- Include sample documents for testing.
- Run validation checks offline.
- Run automated tests with pytest.

## Requirements

- Windows 10 or later.
- Python 3.10+.
- Git.

## Installation

### 1. Install Python

Download Python from "python.org" (https://www.python.org/downloads/).

Make sure to check Add Python to PATH during installation.

To verify:

```
python --version
```

### 2. Clone the Repository

Install Git from "git-scm.com" (https://git-scm.com/), then open PowerShell:

```
git clone https://github.com/youssef25225/syn-youssef-001.git
cd syn-youssef-001
```

The repository is private, so you'll need a GitHub account with access to it.

### 3. Set Up the Environment

Create a virtual environment:

```
python -m venv .venv
```

Activate it:

```
.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run:

```
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then try activating it again.

### 4. Install Dependencies

```
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

### 5. Create the Environment File

```
copy .env.example .env
```

No additional configuration is needed to run the offline checks.

## Running the Project

Run these commands from the project folder.

Check the project requirements:

```
python validation/check_brief_local.py
```

Expected output:

```
All local checks passed
```

Run the offline validator:

```
python validation/emulate_validator_offline.py
```

Expected output:

```
PASS 100 8/8 checks
```

Run the tests:

```
pytest
```

Expected result:

```
177 passed, 3 skipped
```

The skipped tests are related to live API validation.

## About API Validation

All the checks described above run locally. No live API requests are made.

The file "validation/actual_result.json" remains in its approval-controlled state until live validation is authorized.

## Troubleshooting

- Python is not recognized: Check that Python was added to PATH, then reopen PowerShell.
- Activation is blocked: Use the execution policy command mentioned above.
- Installation fails: Upgrade pip and check your internet connection.
- Git asks for authentication: Make sure you're signed in with an account that has access to the repository.

## Project Structure

The repository contains the validation scripts, document-processing code, configuration files, tests, and supporting resources.

## Technologies

Python · Pytest · pypdf · JSON
