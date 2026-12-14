#!/usr/bin/env python3
"""
Asynchronous web directory and file scanner.

Uses asyncio and httpx to check candidate paths from a wordlist.
"""

import argparse
import asyncio
import sys
import time
from typing import List, Tuple

import httpx

GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


class AsyncDirectoryScanner:
    def __init__(
        self,
        target_url: str,
        wordlist: str,
        concurrency: int = 100,
        timeout: int = 3,
        tech_filter: str = None,
    ):
        if not target_url.startswith(("http://", "https://")):
            target_url = f"http://{target_url}"
        self.target_url = target_url.rstrip("/")
        self.wordlist = wordlist
        self.concurrency = concurrency
        self.timeout = timeout
        self.tech_filter = tech_filter
        self.discovered_routes = []

    def load_wordlist(self) -> List[str]:
        """Load candidate paths and optionally filter them by technology."""
        try:
            with open(self.wordlist, "r", errors="ignore") as file:
                routes = []
                for line in file:
                    cleaned = line.strip()
                    if not cleaned or cleaned.startswith("#"):
                        continue

                    if self.tech_filter and not self._matches_tech(
                        cleaned, self.tech_filter
                    ):
                        continue

                    routes.append(cleaned.lstrip("/"))
                return routes
        except FileNotFoundError:
            print(
                f"{RED}[!] Error: Wordlist '{self.wordlist}' not found.{RESET}"
            )
            sys.exit(1)

    def _matches_tech(self, path: str, tech: str) -> bool:
        """Apply a basic path-name filter for the selected technology."""
        tech = tech.lower()
        if tech in ["wordpress", "wp"] and (
            "wp-" in path or "wordpress" in path
        ):
            return True
        elif tech in ["aspnet", "asp"] and (
            path.endswith(".aspx") or path.endswith(".asp")
        ):
            return True
        elif tech == "php" and path.endswith(".php"):
            return True
        return False

    async def check_route(
        self,
        client: httpx.AsyncClient,
        semaphore: asyncio.Semaphore,
        path: str,
    ) -> Tuple[str, int, int]:
        """Request one candidate path without following redirects."""
        url = f"{self.target_url}/{path}"
        async with semaphore:
            try:
                response = await client.get(
                    url, timeout=self.timeout, follow_redirects=False
                )
                return (url, response.status_code, len(response.content))
            except httpx.RequestError:
                return (url, 0, 0)

    async def scan(self):
        paths = self.load_wordlist()
        if not paths:
            print(f"{RED}[!] Error: Empty or unmatched wordlist.{RESET}")
            return

        print(f"{BLUE}[*] Loaded {len(paths)} candidate paths.{RESET}")
        print(f"{YELLOW}[*] Scanning target URL: {self.target_url}{RESET}")
        print(
            f"{YELLOW}[*] Concurrent request limit: {self.concurrency}{RESET}\n"
        )

        start_time = time.time()
        semaphore = asyncio.Semaphore(self.concurrency)
        limits = httpx.Limits(
            max_keepalive_connections=self.concurrency,
            max_connections=self.concurrency,
        )

        async with httpx.AsyncClient(limits=limits, verify=True) as client:
            tasks = [self.check_route(client, semaphore, path) for path in paths]

            completed = 0
            for future in asyncio.as_completed(tasks):
                completed += 1
                url, status, size = await future

                if status not in (404, 0):
                    self.discovered_routes.append((url, status, size))
                    color = GREEN if status == 200 else YELLOW
                    print(
                        f"{color}[+] RESPONSE: {url} "
                        f"(Status: {status}) [Size: {size} bytes]{RESET}"
                    )

                if completed % 500 == 0 or completed == len(paths):
                    print(
                        f"{BLUE}[*] Progress: {completed}/{len(paths)}{RESET}"
                    )

        self.print_summary(time.time() - start_time)

    def print_summary(self, elapsed_time: float):
        print(f"\n{BLUE}{'=' * 60}{RESET}")
        print(f"Time elapsed: {elapsed_time:.2f} seconds")
        print(f"HTTP responses recorded: {len(self.discovered_routes)}")
        print(f"{BLUE}{'=' * 60}{RESET}")
        for url, status, size in self.discovered_routes:
            print(
                f"  {GREEN}✓{RESET} {url:<50} "
                f"[Status: {status:<3}] [Size: {size}]"
            )


def main():
    parser = argparse.ArgumentParser(
        description="Asynchronous web directory and file scanner"
    )
    parser.add_argument("-u", "--url", required=True, help="Target base URL")
    parser.add_argument(
        "-w", "--wordlist", required=True, help="Path to candidate-path wordlist"
    )
    parser.add_argument(
        "-c",
        "--concurrency",
        type=int,
        default=100,
        help="Maximum number of concurrent requests",
    )
    parser.add_argument(
        "--timeout", type=int, default=3, help="Request timeout in seconds"
    )
    parser.add_argument(
        "--tech",
        type=str,
        choices=["wordpress", "aspnet", "php"],
        help="Filter wordlist entries for a selected technology",
    )

    args = parser.parse_args()

    if args.concurrency < 1:
        parser.error("--concurrency must be at least 1")
    if args.timeout < 1:
        parser.error("--timeout must be at least 1")

    scanner = AsyncDirectoryScanner(
        args.url,
        args.wordlist,
        args.concurrency,
        args.timeout,
        args.tech,
    )
    try:
        asyncio.run(scanner.scan())
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[!] Scan interrupted by user.{RESET}")


if __name__ == "__main__":
    main()
