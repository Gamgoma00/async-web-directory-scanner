# Async Web Directory and File Scanner

A Python-based asynchronous tool for checking potential web directories and files on a target web server.

## Features

- Asynchronous HTTP requests using `asyncio` and `httpx`.
- Configurable request concurrency.
- Configurable request timeout.
- HTTP response status and response-size reporting.
- Optional wordlist filtering for WordPress, ASP.NET, and PHP-related paths.

## Requirements

- Python 3.8 or later.
- `httpx`.

## Installation

Install the dependency with:

```bash
python -m pip install httpx
```

## Usage

Display the available command-line options:

```bash
python directory_scanner.py -h
```

Run the scanner against a web server you own or are explicitly authorized to test:

```bash
python directory_scanner.py -u http://127.0.0.1:8000 -w wordlist.txt -c 50 --timeout 5
```

Arguments:

- `-u, --url`: Target base URL.
- `-w, --wordlist`: Path to the wordlist file.
- `-c, --concurrency`: Maximum number of concurrent requests (default: 100).
- `--timeout`: Request timeout in seconds (default: 3).
- `--tech`: Optional wordlist filter: `wordpress`, `aspnet`, or `php`.

The wordlist should contain one candidate path per line. Lines beginning with `#` and blank lines are ignored.

## Disclaimer

This tool is intended for educational use and authorized security testing only. Scan only systems you own or have explicit permission to test.
