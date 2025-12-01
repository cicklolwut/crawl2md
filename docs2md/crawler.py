"""
Web crawler and HTML-to-Markdown converter for docs2md.

Implements BFS crawling of documentation websites with:
- Internal link detection and filtering
- Main content extraction
- HTML to Markdown conversion
- YAML frontmatter generation
"""

import re
import sys
import time
from collections import deque
from datetime import date
from pathlib import Path
from typing import Deque, List, Optional, Set, Tuple, Union
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

from .config import Config


ASSET_EXTENSIONS = frozenset(
    [
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".svg",
        ".ico",
        ".webp",
        ".avif",
        ".js",
        ".css",
        ".pdf",
        ".zip",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".mp3",
        ".mp4",
        ".webm",
        ".ogg",
        ".xml",
        ".json",
        ".rss",
        ".atom",
    ]
)


class DocsCrawler:
    """
    Documentation website crawler that converts pages to Markdown.

    Attributes:
        config: Configuration object with crawl settings.
        base_url: Base URL for the documentation site.
        base_host: Hostname extracted from base_url.
        output_dir: Directory to write Markdown files.
        visited: Set of normalized URLs already processed.
        queue: Queue of URLs to process.
        session: Requests session for HTTP calls.
    """

    config: Config
    start_url: str
    base_url: str
    base_host: str
    output_dir: Path
    restrict_prefix: Optional[str]
    visited: Set[str]
    queue: Deque[str]
    pages_processed: int
    session: requests.Session

    def __init__(self, config: Config) -> None:
        """
        Initialize the crawler with configuration.

        Args:
            config: Configuration object with all settings.

        Raises:
            ValueError: If start_url is not provided in config.
        """
        if not config.start_url:
            raise ValueError("start_url is required")

        self.config = config
        self.start_url = self._normalize_url(config.start_url)

        if config.base_url:
            self.base_url = self._normalize_url(config.base_url)
        else:
            parsed = urlparse(self.start_url)
            self.base_url = f"{parsed.scheme}://{parsed.netloc}"

        self.base_host = urlparse(self.base_url).netloc
        self.output_dir = Path(config.output)

        self.restrict_prefix: Optional[str] = None
        if config.restrict_prefix:
            prefix = config.restrict_prefix.strip()
            if not prefix.startswith("/"):
                prefix = "/" + prefix
            self.restrict_prefix = prefix

        self.visited: Set[str] = set()
        self.queue: Deque[str] = deque()
        self.pages_processed = 0

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": config.user_agent,
                "Accept": (
                    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
                ),
                "Accept-Language": "en-US,en;q=0.5",
            }
        )

    def _log(self, message: str, force: bool = False) -> None:
        """Log a message to stderr if verbose mode is enabled or force is True."""
        if self.config.verbose or force:
            print(message, file=sys.stderr)

    def _normalize_url(self, url: str) -> str:
        """
        Normalize a URL for consistent comparison and storage.

        - Removes fragment identifiers
        - Preserves query parameters

        Args:
            url: URL to normalize.

        Returns:
            Normalized URL string.
        """
        url, _ = urldefrag(url)

        parsed = urlparse(url)

        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            normalized += f"?{parsed.query}"

        return normalized

    def is_internal_doc_link(self, href: str, current_url: str) -> Optional[str]:
        """
        Check if a link is an internal documentation link that should be followed.

        Args:
            href: The href attribute value from an anchor tag.
            current_url: The URL of the page containing this link.

        Returns:
            Normalized absolute URL if internal and should be followed, None otherwise.
        """
        if not href:
            return None

        href = href.strip()

        if href.startswith(("mailto:", "tel:", "javascript:", "data:")):
            return None

        if href.startswith("#"):
            return None

        absolute_url = urljoin(current_url, href)

        normalized = self._normalize_url(absolute_url)

        parsed = urlparse(normalized)

        if parsed.netloc != self.base_host:
            return None

        path_lower = parsed.path.lower()
        for ext in ASSET_EXTENSIONS:
            if path_lower.endswith(ext):
                self._log(f"  Skipping asset: {normalized}")
                return None

        if self.restrict_prefix:
            if not parsed.path.startswith(self.restrict_prefix):
                self._log(f"  Skipping (prefix mismatch): {normalized}")
                return None

        return normalized

    def url_to_filepath(self, url: str) -> Path:
        """
        Convert a URL to a local file path under the output directory.

        Mapping rules:
        - https://example.com/ -> OUTPUT/index.md
        - https://example.com/tutorial/ -> OUTPUT/tutorial.md
        - https://example.com/tutorial/intro/ -> OUTPUT/tutorial/intro.md
        - https://example.com/page -> OUTPUT/page.md

        Args:
            url: The URL to convert.

        Returns:
            Path object for the output Markdown file.

        Raises:
            ValueError: If path traversal is detected.
        """
        parsed = urlparse(url)
        path = parsed.path

        if path.startswith("/"):
            path = path[1:]

        if path.endswith("/"):
            path = path[:-1]

        if not path:
            return self.output_dir / "index.md"

        segments = path.split("/")
        safe_segments = [
            s for s in segments if s and s not in (".", "..") and not s.startswith(".")
        ]

        if not safe_segments:
            raise ValueError(f"Invalid path after sanitization: {url}")

        if len(safe_segments) == 1:
            output_path = self.output_dir / f"{safe_segments[0]}.md"
        else:
            dir_path = self.output_dir / "/".join(safe_segments[:-1])
            output_path = dir_path / f"{safe_segments[-1]}.md"

        try:
            resolved_output = output_path.resolve()
            resolved_base = self.output_dir.resolve()
            resolved_output.relative_to(resolved_base)
        except (ValueError, RuntimeError):
            raise ValueError(f"Path traversal detected: {url}")

        return output_path

    def extract_main_html(self, soup: BeautifulSoup) -> Union[BeautifulSoup, Tag]:
        """
        Extract the main content element from an HTML document.

        Preference order:
        1. <main> element
        2. Element with role="main"
        3. <article> element
        4. <body> element
        5. Entire document (fallback)

        Also removes nav, header, footer, aside elements from the extracted content.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            BeautifulSoup or Tag object containing just the main content.
        """
        main_element = None

        main_element = soup.find("main")

        if not main_element:
            main_element = soup.find(attrs={"role": "main"})

        if not main_element:
            main_element = soup.find("article")

        if not main_element:
            main_element = soup.find("body")

        if not main_element:
            main_element = soup

        from copy import deepcopy

        content = deepcopy(main_element)

        for tag in content.find_all(["nav", "header", "footer", "aside"]):
            tag.decompose()

        for element in content.find_all(
            attrs={"role": ["navigation", "banner", "contentinfo", "complementary"]}
        ):
            element.decompose()

        return content

    def clean_markdown(self, md: str) -> str:
        """
        Clean up generated Markdown text.

        - Collapses more than 2 consecutive newlines to 2
        - Trims leading/trailing whitespace

        Args:
            md: Raw Markdown string.

        Returns:
            Cleaned Markdown string.
        """
        md = re.sub(r"\n{3,}", "\n\n", md)

        md = md.strip()

        return md

    def extract_title(self, soup: BeautifulSoup, url: str) -> str:
        """
        Extract a page title from HTML or derive from URL.

        Rules:
        1. Prefer <title> tag content
        2. If title contains " | ", strip the suffix (site name)
        3. Fallback to deriving from URL path slug

        Args:
            soup: Parsed HTML document.
            url: Page URL for fallback derivation.

        Returns:
            Extracted or derived title string.
        """
        title_tag = soup.find("title")

        if title_tag and title_tag.string:
            title = title_tag.string.strip()

            if " | " in title:
                title = title.split(" | ")[0].strip()

            if title:
                return title

        parsed = urlparse(url)
        path = parsed.path.strip("/")

        if not path:
            return "Home"

        segments = path.split("/")
        slug = segments[-1] if segments else "index"

        title = slug.replace("-", " ").replace("_", " ").title()

        return title

    def build_frontmatter(self, title: str, url: str) -> str:
        """
        Build YAML frontmatter block for a Markdown file.

        Args:
            title: Page title.
            url: Source URL.

        Returns:
            YAML frontmatter string including --- delimiters.
        """
        escaped_title = title.replace('"', '\\"')

        lines = [
            "---",
            f'title: "{escaped_title}"',
            f"source: {url}",
            f"created: {date.today().isoformat()}",
        ]

        if self.config.tags:
            lines.append("tags:")
            for tag in self.config.tags:
                lines.append(f"  - {tag}")

        lines.append("---")
        lines.append("")

        return "\n".join(lines)

    def fetch_and_save(self, url: str) -> Tuple[List[str], bool]:
        """
        Fetch a page, convert to Markdown, save to file, and extract links.

        Args:
            url: URL to fetch and process.

        Returns:
            Tuple of (list of internal link URLs found on the page, success flag).
        """
        self._log(f"Fetching: {url}")

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
        except requests.RequestException as e:
            self._log(f"  Error fetching {url}: {e}", force=True)
            return [], False

        content_type = response.headers.get("Content-Type", "")
        if "text/html" not in content_type and "application/xhtml" not in content_type:
            self._log(f"  Skipping non-HTML content: {content_type}")
            return [], True

        soup = BeautifulSoup(response.text, "html.parser")

        title = self.extract_title(soup, url)

        main_content = self.extract_main_html(soup)

        md = markdownify(str(main_content), heading_style="ATX")
        md = self.clean_markdown(md)

        if not self.config.no_frontmatter:
            frontmatter = self.build_frontmatter(title, url)
            full_content = frontmatter + md
        else:
            full_content = md

        output_path = self.url_to_filepath(url)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_path.write_text(full_content, encoding="utf-8")
        self._log(f"  Saved: {output_path}")

        links = []
        for anchor in soup.find_all("a", href=True):
            href_attr = anchor["href"]
            # BeautifulSoup can return str or list; convert to str
            href = href_attr if isinstance(href_attr, str) else str(href_attr)
            internal_url = self.is_internal_doc_link(href, url)
            if internal_url:
                links.append(internal_url)

        return links, True

    def crawl(self) -> Tuple[int, bool]:
        """
        Execute the BFS crawl starting from the configured start URL.

        Returns:
            Tuple of (number of pages successfully processed, start URL success flag).
        """
        self.queue.append(self.start_url)
        self.visited.add(self.start_url)

        print(f"Starting crawl from: {self.start_url}", file=sys.stderr)
        print(f"Base URL: {self.base_url}", file=sys.stderr)
        print(f"Output directory: {self.output_dir}", file=sys.stderr)
        if self.restrict_prefix:
            print(f"Restricting to prefix: {self.restrict_prefix}", file=sys.stderr)
        print("", file=sys.stderr)

        start_url_success = False
        first_page = True

        while self.queue:
            if self.config.max_pages and self.pages_processed >= self.config.max_pages:
                print(
                    f"\nReached max pages limit ({self.config.max_pages})",
                    file=sys.stderr,
                )
                break

            url = self.queue.popleft()

            new_links, success = self.fetch_and_save(url)

            if first_page:
                start_url_success = success
                first_page = False

            if success:
                self.pages_processed += 1

            for link in new_links:
                if link not in self.visited:
                    self.visited.add(link)
                    self.queue.append(link)
                    self._log(f"  Queued: {link}")

            if self.config.delay > 0 and self.queue:
                time.sleep(self.config.delay)

        print(
            f"\nCrawl complete. Processed {self.pages_processed} pages.",
            file=sys.stderr,
        )
        return self.pages_processed, start_url_success
