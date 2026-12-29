# Media Review System

A CLI-based application built with Python and SQLite.

## Current Module: User Management

Features:
- Register users
- Enforce unique usernames
- Hash passwords
- List registered users
- View user details
- Automated tests using pytest

## Requirements

- Python 3.10+
- pytest

## Setup

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Activate the virtual environment before running the application.

## Commands

Register a user:

```bash
python media_review.py --add-user alice
```

List users:

```bash
python media_review.py --list-users
```

Show a user:

```bash
python media_review.py --show-user 1
```

Display help:

```bash
python media_review.py --help
```

## Run Tests

```bash
python -m pytest -v
```
