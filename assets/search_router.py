#!/usr/bin/env python3
"""
search_router.py - Unified Search Router for DeepScout

A single interface that routes search queries to appropriate search backends.
Supports academic, news, code, and social media searches with automatic
capability detection and fallback strategies.

Part of the DeepScout research sub-skill for PPT production studio.
"""

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus, urlencode
from urllib.request import Request, urlopen

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Network timeout for all HTTP requests (seconds)
REQUEST_TIMEOUT = 5

# Delay between API calls in batch mode to respect rate limits (seconds)
BATCH_DELAY = 0.5

# User-Agent header for HTTP requests
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36 DeepScout-SearchRouter/1.0"
)

# Auto-detect path to news-aggregator's fetch_news.py
NEWS_AGGREGATOR_PATH = None  # Will be set by _detect_news_aggregator()

# Cached capability detection results (populated by detect_capabilities)
_capability_cache = None


# ---------------------------------------------------------------------------
# Routing Table: dimension type -> preferred backends (in priority order)
# ---------------------------------------------------------------------------

ROUTING_TABLE = {
    "industry_data":    ["news_search", "web_search", "social_cn_search"],
    "academic":         ["academic_search", "web_search"],
    "technical":        ["code_search", "web_search"],
    "market_sentiment": ["social_cn_search", "social_en_search", "web_search"],
    "policy":           ["web_search", "news_search"],
    "company":          ["web_search", "news_search"],
    "trend":            ["news_search", "web_search", "academic_search"],
    "general":          ["web_search", "news_search"],
}

# Topic-to-source mapping for news_search backend
TOPIC_SOURCE_MAP = {
    "tech":       "hackernews,github,huggingface,producthunt",
    "ai":         "hackernews,huggingface,latentspace_ainews,ai_newsletters",
    "business":   "36kr,wallstreetcn",
    "finance":    "wallstreetcn,36kr",
    "china":      "36kr,weibo,v2ex,tencent",
    "startup":    "hackernews,producthunt,36kr",
    "social":     "weibo,v2ex,tencent",
    "general":    "all",
}


# ---------------------------------------------------------------------------
# Utility Functions
# ---------------------------------------------------------------------------

def _http_get(url: str, headers: dict = None, timeout: int = REQUEST_TIMEOUT) -> bytes:
    """Perform an HTTP GET request and return the response body as bytes.

    Args:
        url: The URL to fetch.
        headers: Optional dict of HTTP headers.
        timeout: Request timeout in seconds.

    Returns:
        Response body as bytes.

    Raises:
        HTTPError: On non-2xx responses.
        URLError: On connection failures.
        socket.timeout: On timeout.
    """
    req = Request(url)
    req.add_header("User-Agent", USER_AGENT)
    if headers:
        for key, value in headers.items():
            req.add_header(key, value)
    return urlopen(req, timeout=timeout).read()


def _http_get_json(url: str, headers: dict = None, timeout: int = REQUEST_TIMEOUT) -> dict:
    """Perform an HTTP GET and parse the response as JSON.

    Args:
        url: The URL to fetch.
        headers: Optional dict of HTTP headers.
        timeout: Request timeout in seconds.

    Returns:
        Parsed JSON as a dict or list.
    """
    data = _http_get(url, headers=headers, timeout=timeout)
    return json.loads(data.decode("utf-8"))


def _can_reach_host(hostname: str, port: int = 443, timeout: float = 3.0) -> bool:
    """Test whether a remote host is reachable via TCP connection.

    Args:
        hostname: The hostname to test.
        port: The port to connect to (default 443 for HTTPS).
        timeout: Connection timeout in seconds.

    Returns:
        True if connection succeeded, False otherwise.
    """
    try:
        sock = socket.create_connection((hostname, port), timeout=timeout)
        sock.close()
        return True
    except (socket.timeout, socket.error, OSError):
        return False


def _detect_news_aggregator() -> str | None:
    """Auto-detect the path to news-aggregator's fetch_news.py.

    Search strategy:
    1. Relative to this script's location (../../news-aggregator-skill/scripts/fetch_news.py)
    2. Common Qoder skill paths (~/.qoderwork/skills/news-aggregator-skill/scripts/fetch_news.py)
    3. Environment variable NEWS_AGGREGATOR_PATH

    Returns:
        Absolute path to fetch_news.py if found, None otherwise.
    """
    # Check environment variable first
    env_path = os.environ.get("NEWS_AGGREGATOR_PATH")
    if env_path and os.path.isfile(env_path):
        return env_path

    # Relative to this script
    this_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        # Go up from assets/ to skill root, then to skills dir, then to news-aggregator
        os.path.join(this_dir, "..", "..", "news-aggregator-skill", "scripts", "fetch_news.py"),
        # Common absolute paths
        os.path.expanduser("~/.qoderwork/skills/news-aggregator-skill/scripts/fetch_news.py"),
        # Windows common path
        os.path.expanduser("~\\.qoderwork\\skills\\news-aggregator-skill\\scripts\\fetch_news.py"),
    ]

    for candidate in candidates:
        candidate = os.path.normpath(candidate)
        if os.path.isfile(candidate):
            return candidate

    return None


def _get_news_aggregator_path() -> str | None:
    """Return the cached news aggregator path, detecting it if necessary."""
    global NEWS_AGGREGATOR_PATH
    if NEWS_AGGREGATOR_PATH is None:
        NEWS_AGGREGATOR_PATH = _detect_news_aggregator()
    return NEWS_AGGREGATOR_PATH


def _infer_topic(query: str) -> str:
    """Infer the topic category from a search query for source selection.

    Args:
        query: The search query string.

    Returns:
        A topic key from TOPIC_SOURCE_MAP.
    """
    query_lower = query.lower()

    tech_keywords = [
        "ai", "ml", "deep learning", "machine learning", "neural",
        "llm", "gpt", "transformer", "diffusion", "model",
    ]
    business_keywords = [
        "market", "stock", "finance", "investment", "ipo",
        "revenue", "profit", "valuation", "funding", "vc",
    ]
    china_keywords = [
        "china", "chinese", "beijing", "shanghai", "shenzhen",
        "alibaba", "tencent", "bytedance", "baidu",
    ]
    startup_keywords = [
        "startup", "launch", "seed", "series a", "ycombinator", "yc",
    ]

    if any(kw in query_lower for kw in tech_keywords):
        return "ai"
    if any(kw in query_lower for kw in business_keywords):
        return "business"
    if any(kw in query_lower for kw in china_keywords):
        return "china"
    if any(kw in query_lower for kw in startup_keywords):
        return "startup"

    return "general"


def _truncate(text: str, max_len: int = 300) -> str:
    """Truncate text to a maximum length with ellipsis."""
    if not text:
        return ""
    text = text.strip().replace("\n", " ").replace("\r", " ")
    if len(text) <= max_len:
        return text
    return text[: max_len - 3].rstrip() + "..."


# ---------------------------------------------------------------------------
# Search Backend: web_search (signal to LLM agent)
# ---------------------------------------------------------------------------

def web_search(query: str, limit: int = 10) -> dict:
    """Return a search suggestion signal for the LLM agent to use WebSearch.

    This backend does not perform actual web searches. Instead, it returns
    a structured suggestion that the LLM agent should use its built-in
    WebSearch tool to execute the query.

    Args:
        query: The search query.
        limit: Suggested number of results.

    Returns:
        A dict with search suggestion metadata.
    """
    return {
        "backend": "web_search",
        "type": "suggestion",
        "suggestion": (
            f"Use the WebSearch tool to search for: {query}. "
            f"Request up to {limit} results."
        ),
        "query": query,
        "results": [],
    }


# ---------------------------------------------------------------------------
# Search Backend: academic_search (ArXiv + Semantic Scholar)
# ---------------------------------------------------------------------------

def _search_arxiv(query: str, max_results: int = 10) -> list:
    """Search ArXiv for academic papers.

    Args:
        query: The search query.
        max_results: Maximum number of results to return.

    Returns:
        List of paper dicts with keys: title, authors, abstract,
        arxiv_id, pdf_url, categories, published.
    """
    params = urlencode({
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    })
    url = f"http://export.arxiv.org/api/query?{params}"

    try:
        xml_data = _http_get(url, timeout=REQUEST_TIMEOUT)
    except Exception as e:
        raise RuntimeError(f"ArXiv API request failed: {e}") from e

    # Parse Atom XML
    # Namespace map
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }

    results = []
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        raise RuntimeError(f"ArXiv XML parse error: {e}") from e

    for entry in root.findall("atom:entry", ns):
        title_el = entry.find("atom:title", ns)
        summary_el = entry.find("atom:summary", ns)
        published_el = entry.find("atom:published", ns)
        id_el = entry.find("atom:id", ns)

        title = title_el.text.strip() if title_el is not None and title_el.text else ""
        abstract = summary_el.text.strip() if summary_el is not None and summary_el.text else ""
        published = published_el.text.strip() if published_el is not None and published_el.text else ""

        # Extract arxiv ID from the ID URL (e.g., http://arxiv.org/abs/2301.12345v1)
        arxiv_id = ""
        if id_el is not None and id_el.text:
            arxiv_id = id_el.text.strip().split("/abs/")[-1]

        # PDF URL
        pdf_url = ""
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf":
                pdf_url = link.get("href", "")
                break

        # Authors
        authors = []
        for author in entry.findall("atom:author", ns):
            name_el = author.find("atom:name", ns)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        # Categories
        categories = []
        for cat in entry.findall("atom:category", ns):
            term = cat.get("term", "")
            if term:
                categories.append(term)

        results.append({
            "title": title,
            "authors": authors,
            "abstract": _truncate(abstract, 500),
            "arxiv_id": arxiv_id,
            "pdf_url": pdf_url,
            "categories": categories,
            "published": published,
            "url": f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else "",
            "source": "ArXiv",
        })

    return results


def _search_semantic_scholar(query: str, limit: int = 10) -> list:
    """Search Semantic Scholar for academic papers.

    Args:
        query: The search query.
        limit: Maximum number of results to return.

    Returns:
        List of paper dicts with keys: title, authors, year,
        citation_count, tldr, url, is_open_access.
    """
    fields = "title,authors,year,citationCount,tldr,url,isOpenAccess"
    params = urlencode({
        "query": query,
        "limit": limit,
        "fields": fields,
    })
    url = f"https://api.semanticscholar.org/graph/v1/paper/search?{params}"

    try:
        data = _http_get_json(url, timeout=REQUEST_TIMEOUT)
    except HTTPError as e:
        if e.code == 429:
            raise RuntimeError("Semantic Scholar rate limit exceeded") from e
        raise RuntimeError(f"Semantic Scholar API error: HTTP {e.code}") from e
    except Exception as e:
        raise RuntimeError(f"Semantic Scholar API request failed: {e}") from e

    results = []
    papers = data.get("data", []) if isinstance(data, dict) else []

    for paper in papers:
        authors = []
        for author in paper.get("authors", []):
            name = author.get("name", "")
            if name:
                authors.append(name)

        tldr_data = paper.get("tldr")
        tldr = tldr_data.get("text", "") if isinstance(tldr_data, dict) else ""

        paper_id = paper.get("paperId", "")
        paper_url = paper.get("url") or (
            f"https://www.semanticscholar.org/paper/{paper_id}" if paper_id else ""
        )

        results.append({
            "title": paper.get("title", ""),
            "authors": authors,
            "year": paper.get("year"),
            "citation_count": paper.get("citationCount", 0),
            "tldr": _truncate(tldr, 300),
            "url": paper_url,
            "is_open_access": paper.get("isOpenAccess", False),
            "source": "Semantic Scholar",
        })

    return results


def academic_search(query: str, limit: int = 10) -> dict:
    """Search academic sources (ArXiv and Semantic Scholar).

    Queries both ArXiv and Semantic Scholar APIs, merging results.

    Args:
        query: The search query.
        limit: Maximum results per source.

    Returns:
        Dict with backend name, results list, and any errors.
    """
    results = []
    errors = []

    # Try ArXiv
    try:
        arxiv_results = _search_arxiv(query, max_results=limit)
        for item in arxiv_results:
            results.append({
                "title": item["title"],
                "url": item.get("url", ""),
                "snippet": item["abstract"],
                "source": "ArXiv",
                "metadata": {
                    "authors": item["authors"],
                    "arxiv_id": item["arxiv_id"],
                    "pdf_url": item["pdf_url"],
                    "categories": item["categories"],
                    "published": item["published"],
                },
            })
    except Exception as e:
        errors.append({"backend": "arxiv", "error": str(e)})

    # Try Semantic Scholar
    try:
        s2_results = _search_semantic_scholar(query, limit=limit)
        for item in s2_results:
            results.append({
                "title": item["title"],
                "url": item.get("url", ""),
                "snippet": item.get("tldr", ""),
                "source": "Semantic Scholar",
                "metadata": {
                    "authors": item["authors"],
                    "year": item["year"],
                    "citation_count": item["citation_count"],
                    "is_open_access": item["is_open_access"],
                },
            })
    except Exception as e:
        errors.append({"backend": "semantic_scholar", "error": str(e)})

    return {
        "backend": "academic_search",
        "type": "results",
        "query": query,
        "results": results,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Search Backend: news_search (via news-aggregator fetch_news.py)
# ---------------------------------------------------------------------------

def news_search(query: str, limit: int = 10, sources: str = None) -> dict:
    """Search news sources via the news-aggregator's fetch_news.py.

    Invokes fetch_news.py as a subprocess, passing appropriate source
    and keyword parameters. Falls back to web_search suggestion if
    fetch_news.py is not available.

    Args:
        query: The search query / keywords.
        limit: Maximum results per source.
        sources: Comma-separated source names. If None, auto-detected
                 from query topic.

    Returns:
        Dict with backend name, results list, and any errors.
    """
    fetch_news_path = _get_news_aggregator_path()
    errors = []

    if not fetch_news_path:
        # Fall back to web_search suggestion
        suggestion = web_search(query, limit)
        return {
            "backend": "news_search",
            "type": "fallback",
            "query": query,
            "results": [],
            "suggestion": (
                f"fetch_news.py not found. {suggestion['suggestion']}"
            ),
            "errors": [{
                "backend": "news_search",
                "error": "fetch_news.py not found; install news-aggregator-skill",
            }],
        }

    # Auto-detect sources based on query topic
    if not sources:
        topic = _infer_topic(query)
        sources = TOPIC_SOURCE_MAP.get(topic, "all")

    # Determine Python executable
    python_exe = sys.executable or "python3"

    cmd = [
        python_exe,
        fetch_news_path,
        "--source", sources,
        "--keyword", query,
        "--limit", str(limit),
        "--no-save",
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,  # Generous timeout for network fetchers
        )

        if proc.returncode != 0:
            stderr_msg = proc.stderr.strip() if proc.stderr else "Unknown error"
            errors.append({
                "backend": "news_search",
                "error": f"fetch_news.py exited with code {proc.returncode}: {stderr_msg[:200]}",
            })
            # Try to parse stdout anyway (partial results)
            if not proc.stdout.strip():
                return {
                    "backend": "news_search",
                    "type": "error",
                    "query": query,
                    "results": [],
                    "errors": errors,
                }

        # Parse JSON stdout
        stdout_text = proc.stdout.strip()
        if not stdout_text:
            return {
                "backend": "news_search",
                "type": "results",
                "query": query,
                "results": [],
                "errors": errors,
            }

        raw_items = json.loads(stdout_text)
        if not isinstance(raw_items, list):
            raw_items = raw_items.get("results", raw_items.get("items", []))

        results = []
        for item in raw_items:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": _truncate(item.get("content", item.get("description", "")), 300),
                "source": item.get("source", "news-aggregator"),
                "metadata": {
                    "raw_source": item.get("source", ""),
                    "has_content": bool(item.get("content")),
                },
            })

        return {
            "backend": "news_search",
            "type": "results",
            "query": query,
            "results": results,
            "errors": errors,
        }

    except subprocess.TimeoutExpired:
        errors.append({
            "backend": "news_search",
            "error": "fetch_news.py subprocess timed out after 60 seconds",
        })
        return {
            "backend": "news_search",
            "type": "error",
            "query": query,
            "results": [],
            "errors": errors,
        }
    except json.JSONDecodeError as e:
        errors.append({
            "backend": "news_search",
            "error": f"Failed to parse fetch_news.py JSON output: {e}",
        })
        return {
            "backend": "news_search",
            "type": "error",
            "query": query,
            "results": [],
            "errors": errors,
        }
    except FileNotFoundError:
        errors.append({
            "backend": "news_search",
            "error": f"Python executable not found: {python_exe}",
        })
        return {
            "backend": "news_search",
            "type": "error",
            "query": query,
            "results": [],
            "errors": errors,
        }
    except Exception as e:
        errors.append({
            "backend": "news_search",
            "error": f"Unexpected error invoking fetch_news.py: {e}",
        })
        return {
            "backend": "news_search",
            "type": "error",
            "query": query,
            "results": [],
            "errors": errors,
        }


# ---------------------------------------------------------------------------
# Search Backend: code_search (GitHub + Stack Exchange)
# ---------------------------------------------------------------------------

def _search_github_repos(query: str, limit: int = 10) -> list:
    """Search GitHub repositories via the GitHub Search API.

    Args:
        query: The search query.
        limit: Maximum number of results (max 100).

    Returns:
        List of repo dicts with keys: title, url, description,
        stars, language, topics, updated_at.
    """
    params = urlencode({
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": min(limit, 100),
    })
    url = f"https://api.github.com/search/repositories?{params}"

    headers = {
        "Accept": "application/vnd.github.v3+json",
    }

    try:
        data = _http_get_json(url, headers=headers, timeout=REQUEST_TIMEOUT)
    except HTTPError as e:
        if e.code == 403:
            raise RuntimeError("GitHub API rate limit exceeded (unauthenticated)") from e
        raise RuntimeError(f"GitHub API error: HTTP {e.code}") from e
    except Exception as e:
        raise RuntimeError(f"GitHub API request failed: {e}") from e

    results = []
    items = data.get("items", []) if isinstance(data, dict) else []

    for repo in items:
        results.append({
            "title": repo.get("full_name", ""),
            "url": repo.get("html_url", ""),
            "description": _truncate(repo.get("description", ""), 300),
            "stars": repo.get("stargazers_count", 0),
            "language": repo.get("language", ""),
            "topics": repo.get("topics", []),
            "updated_at": repo.get("updated_at", ""),
            "source": "GitHub",
        })

    return results


def _search_stackexchange(query: str, limit: int = 10, tagged: str = None) -> list:
    """Search Stack Exchange questions via the Stack Exchange API.

    Args:
        query: The search query.
        limit: Maximum number of results.
        tagged: Optional comma-separated tags to filter by.

    Returns:
        List of question dicts with keys: title, url, snippet,
        answer_count, score, tags, is_answered.
    """
    params = {
        "q": query,
        "site": "stackoverflow",
        "order": "desc",
        "sort": "relevance",
        "pagesize": min(limit, 100),
    }
    if tagged:
        params["tagged"] = tagged

    url = f"https://api.stackexchange.com/2.3/search/advanced?{urlencode(params)}"

    try:
        data = _http_get_json(url, timeout=REQUEST_TIMEOUT)
    except HTTPError as e:
        if e.code == 429:
            raise RuntimeError("Stack Exchange API rate limit exceeded") from e
        raise RuntimeError(f"Stack Exchange API error: HTTP {e.code}") from e
    except Exception as e:
        raise RuntimeError(f"Stack Exchange API request failed: {e}") from e

    results = []
    items = data.get("items", []) if isinstance(data, dict) else []

    for item in items:
        # Strip HTML tags from body for snippet
        body = item.get("body", "")
        # Simple HTML stripping (avoid importing re for this)
        snippet = body
        while "<" in snippet and ">" in snippet:
            start = snippet.index("<")
            end = snippet.index(">", start) + 1
            snippet = snippet[:start] + " " + snippet[end:]
        snippet = _truncate(snippet.strip(), 300)

        results.append({
            "title": item.get("title", ""),
            "url": item.get("link", ""),
            "snippet": snippet,
            "answer_count": item.get("answer_count", 0),
            "score": item.get("score", 0),
            "tags": item.get("tags", []),
            "is_answered": item.get("is_answered", False),
            "source": "Stack Overflow",
        })

    return results


def code_search(query: str, limit: int = 10) -> dict:
    """Search code-related sources (GitHub and Stack Overflow).

    Args:
        query: The search query.
        limit: Maximum results per source.

    Returns:
        Dict with backend name, results list, and any errors.
    """
    results = []
    errors = []

    # Try GitHub
    try:
        gh_results = _search_github_repos(query, limit=limit)
        for item in gh_results:
            results.append({
                "title": item["title"],
                "url": item["url"],
                "snippet": item["description"],
                "source": "GitHub",
                "metadata": {
                    "stars": item["stars"],
                    "language": item["language"],
                    "topics": item["topics"],
                    "updated_at": item["updated_at"],
                },
            })
    except Exception as e:
        errors.append({"backend": "github", "error": str(e)})

    # Try Stack Exchange
    try:
        se_results = _search_stackexchange(query, limit=limit)
        for item in se_results:
            results.append({
                "title": item["title"],
                "url": item["url"],
                "snippet": item["snippet"],
                "source": "Stack Overflow",
                "metadata": {
                    "answer_count": item["answer_count"],
                    "score": item["score"],
                    "tags": item["tags"],
                    "is_answered": item["is_answered"],
                },
            })
    except Exception as e:
        errors.append({"backend": "stackexchange", "error": str(e)})

    return {
        "backend": "code_search",
        "type": "results",
        "query": query,
        "results": results,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Search Backend: social_cn_search (signal / fallback)
# ---------------------------------------------------------------------------

def social_cn_search(query: str, limit: int = 10) -> dict:
    """Search Chinese social media sources.

    This backend requires cookies and specific platform access that cannot
    be done without manual setup. Returns a signal to use the
    sn-search-social-cn skill, and falls back to web_search with
    Chinese-specific query reformulation.

    Args:
        query: The search query.
        limit: Maximum results.

    Returns:
        Dict with suggestion and web_search fallback.
    """
    # Reformulate query for Chinese platforms
    cn_keywords = ["中国", "行业", "市场", "趋势", "分析"]
    # Check if query already contains Chinese characters
    has_chinese = any("\u4e00" <= ch <= "\u9fff" for ch in query)

    if not has_chinese:
        # Suggest Chinese reformulation
        reformulated = f"{query} 中国市场 行业分析"
    else:
        reformulated = query

    suggestion = web_search(reformulated, limit)

    return {
        "backend": "social_cn_search",
        "type": "suggestion",
        "query": query,
        "results": [],
        "suggestion": (
            f"Chinese social media search requires cookies/platform access. "
            f"Use the sn-search-social-cn skill for Weibo, Zhihu, Xiaohongshu searches. "
            f"Alternatively, {suggestion['suggestion']}"
        ),
        "reformulated_query": reformulated,
    }


# ---------------------------------------------------------------------------
# Search Backend: social_en_search (Reddit)
# ---------------------------------------------------------------------------

def _search_reddit(query: str, limit: int = 10, time_filter: str = "year") -> list:
    """Search Reddit posts via the public JSON API.

    Args:
        query: The search query.
        limit: Maximum number of results.
        time_filter: Time filter ('hour', 'day', 'week', 'month', 'year', 'all').

    Returns:
        List of post dicts with keys: title, url, subreddit,
        score, num_comments, selftext, permalink.
    """
    params = urlencode({
        "q": query,
        "sort": "relevance",
        "limit": min(limit, 100),
        "t": time_filter,
    })
    url = f"https://www.reddit.com/search.json?{params}"

    headers = {
        "User-Agent": "DeepScout-SearchRouter/1.0 (research tool)",
    }

    try:
        data = _http_get_json(url, headers=headers, timeout=REQUEST_TIMEOUT)
    except HTTPError as e:
        if e.code == 429:
            raise RuntimeError("Reddit API rate limit exceeded") from e
        raise RuntimeError(f"Reddit API error: HTTP {e.code}") from e
    except Exception as e:
        raise RuntimeError(f"Reddit API request failed: {e}") from e

    results = []
    children = []
    if isinstance(data, dict):
        children = data.get("data", {}).get("children", [])

    for child in children:
        post = child.get("data", {})

        selftext = post.get("selftext", "")
        # Reddit selftext can be very long; truncate
        snippet = _truncate(selftext, 300) if selftext else _truncate(post.get("title", ""), 300)

        permalink = post.get("permalink", "")
        post_url = f"https://www.reddit.com{permalink}" if permalink else post.get("url", "")

        results.append({
            "title": post.get("title", ""),
            "url": post_url,
            "subreddit": post.get("subreddit", ""),
            "score": post.get("score", 0),
            "num_comments": post.get("num_comments", 0),
            "snippet": snippet,
            "source": f"Reddit (r/{post.get('subreddit', 'unknown')})",
        })

    return results


def social_en_search(query: str, limit: int = 10) -> dict:
    """Search English social media (Reddit).

    Args:
        query: The search query.
        limit: Maximum results.

    Returns:
        Dict with backend name, results list, and any errors.
    """
    results = []
    errors = []

    try:
        reddit_results = _search_reddit(query, limit=limit)
        for item in reddit_results:
            results.append({
                "title": item["title"],
                "url": item["url"],
                "snippet": item["snippet"],
                "source": item["source"],
                "metadata": {
                    "subreddit": item["subreddit"],
                    "score": item["score"],
                    "num_comments": item["num_comments"],
                },
            })
    except Exception as e:
        errors.append({"backend": "reddit", "error": str(e)})

    # If Reddit failed entirely, suggest web_search as fallback
    suggestions = []
    if not results:
        ws = web_search(query, limit)
        suggestions.append(ws["suggestion"])

    return {
        "backend": "social_en_search",
        "type": "results" if results else "suggestion",
        "query": query,
        "results": results,
        "suggestions": suggestions,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Capability Detection
# ---------------------------------------------------------------------------

def detect_capabilities() -> dict:
    """Check which search backends are currently available.

    Tests connectivity to each backend's API endpoints with a lightweight
    TCP connection test (3-second timeout). Results are cached for the
    duration of the session.

    Returns:
        Dict mapping backend names to boolean availability.
    """
    global _capability_cache
    if _capability_cache is not None:
        return dict(_capability_cache)  # Return a copy

    capabilities = {}

    # web_search: always available (LLM built-in)
    capabilities["web_search"] = True

    # academic_search: can we reach arxiv.org and semanticscholar.org?
    arxiv_reachable = _can_reach_host("export.arxiv.org", port=80, timeout=3)
    s2_reachable = _can_reach_host("api.semanticscholar.org", port=443, timeout=3)
    capabilities["academic_search"] = arxiv_reachable or s2_reachable

    # news_search: is fetch_news.py found?
    capabilities["news_search"] = _get_news_aggregator_path() is not None

    # code_search: can we reach api.github.com and api.stackexchange.com?
    github_reachable = _can_reach_host("api.github.com", port=443, timeout=3)
    se_reachable = _can_reach_host("api.stackexchange.com", port=443, timeout=3)
    capabilities["code_search"] = github_reachable or se_reachable

    # social_en_search: can we reach reddit.com?
    capabilities["social_en_search"] = _can_reach_host("www.reddit.com", port=443, timeout=3)

    # social_cn_search: requires platform cookies, not auto-detectable
    # Check if the sn-search-social-cn skill directory exists as a proxy
    cn_skill_paths = [
        os.path.expanduser("~/.qoderwork/skills/sn-search-social-cn"),
        os.path.expanduser("~\\.qoderwork\\skills\\sn-search-social-cn"),
    ]
    capabilities["social_cn_search"] = any(os.path.isdir(p) for p in cn_skill_paths)

    _capability_cache = capabilities
    return dict(capabilities)


# ---------------------------------------------------------------------------
# Backend Dispatcher
# ---------------------------------------------------------------------------

# Map backend names to their callable functions
_BACKEND_FUNCTIONS = {
    "web_search": web_search,
    "academic_search": academic_search,
    "news_search": news_search,
    "code_search": code_search,
    "social_cn_search": social_cn_search,
    "social_en_search": social_en_search,
}


def _call_backend(backend_name: str, query: str, limit: int) -> dict:
    """Call a specific search backend by name.

    Args:
        backend_name: Name of the backend (must be in _BACKEND_FUNCTIONS).
        query: The search query.
        limit: Maximum results.

    Returns:
        The backend's response dict.

    Raises:
        ValueError: If backend_name is unknown.
    """
    func = _BACKEND_FUNCTIONS.get(backend_name)
    if func is None:
        raise ValueError(f"Unknown search backend: {backend_name!r}. "
                         f"Available: {list(_BACKEND_FUNCTIONS.keys())}")
    return func(query, limit=limit)


# ---------------------------------------------------------------------------
# Core Routing Logic
# ---------------------------------------------------------------------------

def route_search(query: str, dimension_type: str, limit: int = 10) -> dict:
    """Route a search query to appropriate backends based on dimension type.

    Looks up the dimension_type in the ROUTING_TABLE to determine which
    backends to try, then executes them in order, collecting results.
    Backends that fail are recorded in errors but do not stop the search.

    Args:
        query: The search query string.
        dimension_type: The type of information being sought. Must be
                        a key in ROUTING_TABLE (e.g., 'academic', 'technical').
                        Falls back to 'general' if unknown.
        limit: Maximum results per backend.

    Returns:
        A dict with the following structure:
        {
            "query": str,
            "dimension_type": str,
            "backends_tried": [str],
            "results": [
                {
                    "title": str,
                    "url": str,
                    "snippet": str,
                    "source": str,
                    "metadata": {...}
                }
            ],
            "suggestions": [str],  # WebSearch suggestions for LLM to execute
            "errors": [{"backend": str, "error": str}]
        }
    """
    # Normalize dimension type
    dim = dimension_type.lower().strip()
    if dim not in ROUTING_TABLE:
        dim = "general"

    backend_names = ROUTING_TABLE[dim]
    all_results = []
    all_suggestions = []
    all_errors = []
    backends_tried = []

    for backend_name in backend_names:
        backends_tried.append(backend_name)

        try:
            response = _call_backend(backend_name, query, limit)
        except Exception as e:
            all_errors.append({
                "backend": backend_name,
                "error": f"Backend invocation failed: {e}",
            })
            continue

        # Collect results
        backend_results = response.get("results", [])
        if backend_results:
            all_results.extend(backend_results)

        # Collect suggestions
        if response.get("type") == "suggestion":
            suggestion = response.get("suggestion", "")
            if suggestion:
                all_suggestions.append(suggestion)

        # Collect per-backend suggestions list
        for s in response.get("suggestions", []):
            if s not in all_suggestions:
                all_suggestions.append(s)

        # Collect errors
        backend_errors = response.get("errors", [])
        if backend_errors:
            all_errors.extend(backend_errors)

    return {
        "query": query,
        "dimension_type": dim,
        "backends_tried": backends_tried,
        "results": all_results,
        "suggestions": all_suggestions,
        "errors": all_errors,
    }


# ---------------------------------------------------------------------------
# Batch Search
# ---------------------------------------------------------------------------

def batch_search(queries: list) -> dict:
    """Execute multiple routed searches with deduplication.

    Each query is processed through route_search. Results are aggregated
    and deduplicated by URL. A delay of BATCH_DELAY seconds is inserted
    between queries to respect API rate limits.

    Args:
        queries: List of query dicts, each with keys:
                 - "query": str (required)
                 - "dimension_type": str (required)
                 - "limit": int (optional, default 10)

    Returns:
        A dict with the following structure:
        {
            "total_queries": int,
            "total_results": int,
            "total_unique_results": int,
            "queries": [
                {
                    "query": str,
                    "dimension_type": str,
                    "result_count": int,
                    "backends_tried": [str],
                    "errors": [...]
                }
            ],
            "results": [
                {"title": str, "url": str, "snippet": str, "source": str, "metadata": {...}}
            ],
            "suggestions": [str],
            "errors": [{"backend": str, "error": str, "query": str}]
        }
    """
    all_results = []
    all_suggestions = []
    all_errors = []
    query_summaries = []
    seen_urls = set()

    for i, q in enumerate(queries):
        query_text = q.get("query", "")
        dim_type = q.get("dimension_type", "general")
        limit = q.get("limit", 10)

        if not query_text:
            all_errors.append({
                "backend": "batch",
                "error": f"Query at index {i} is empty, skipped",
                "query": "",
            })
            continue

        response = route_search(query_text, dim_type, limit=limit)

        # Deduplicate results by URL
        unique_count = 0
        for result in response.get("results", []):
            url = result.get("url", "")
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            all_results.append(result)
            unique_count += 1

        # Collect suggestions (deduplicate)
        for s in response.get("suggestions", []):
            if s not in all_suggestions:
                all_suggestions.append(s)

        # Tag errors with the originating query
        for err in response.get("errors", []):
            err_copy = dict(err)
            err_copy["query"] = query_text
            all_errors.append(err_copy)

        query_summaries.append({
            "query": query_text,
            "dimension_type": dim_type,
            "result_count": unique_count,
            "backends_tried": response.get("backends_tried", []),
            "errors": response.get("errors", []),
        })

        # Rate limiting: delay between queries (skip after last)
        if i < len(queries) - 1:
            time.sleep(BATCH_DELAY)

    return {
        "total_queries": len(queries),
        "total_results": len(all_results),
        "total_unique_results": len(all_results),
        "queries": query_summaries,
        "results": all_results,
        "suggestions": all_suggestions,
        "errors": all_errors,
    }


# ---------------------------------------------------------------------------
# CLI Interface
# ---------------------------------------------------------------------------

def _format_results_text(response: dict) -> str:
    """Format search results as human-readable text for CLI output.

    Args:
        response: The search response dict.

    Returns:
        Formatted string.
    """
    lines = []

    query = response.get("query", "")
    dim = response.get("dimension_type", "")

    if query:
        lines.append(f"Query: {query}")
    if dim:
        lines.append(f"Dimension: {dim}")

    backends = response.get("backends_tried", [])
    if backends:
        lines.append(f"Backends: {', '.join(backends)}")

    lines.append("")

    results = response.get("results", [])
    if results:
        lines.append(f"Results ({len(results)} found):")
        lines.append("-" * 60)
        for i, r in enumerate(results, 1):
            title = r.get("title", "Untitled")
            url = r.get("url", "")
            snippet = r.get("snippet", "")
            source = r.get("source", "")

            lines.append(f"  [{i}] {title}")
            if source:
                lines.append(f"      Source: {source}")
            if url:
                lines.append(f"      URL: {url}")
            if snippet:
                lines.append(f"      {snippet}")
            lines.append("")
    else:
        lines.append("No results found.")
        lines.append("")

    suggestions = response.get("suggestions", [])
    if suggestions:
        lines.append("Suggestions (for LLM agent to execute):")
        for s in suggestions:
            lines.append(f"  * {s}")
        lines.append("")

    errors = response.get("errors", [])
    if errors:
        lines.append("Errors:")
        for e in errors:
            backend = e.get("backend", "unknown")
            error = e.get("error", "unknown error")
            lines.append(f"  [{backend}] {error}")
        lines.append("")

    return "\n".join(lines)


def _format_batch_text(response: dict) -> str:
    """Format batch search results as human-readable text.

    Args:
        response: The batch search response dict.

    Returns:
        Formatted string.
    """
    lines = []
    lines.append(f"Batch Search Summary")
    lines.append(f"=" * 60)
    lines.append(f"Total queries: {response.get('total_queries', 0)}")
    lines.append(f"Total unique results: {response.get('total_unique_results', 0)}")
    lines.append("")

    for i, q in enumerate(response.get("queries", []), 1):
        lines.append(f"Query {i}: {q.get('query', '')}")
        lines.append(f"  Dimension: {q.get('dimension_type', '')}")
        lines.append(f"  Backends: {', '.join(q.get('backends_tried', []))}")
        lines.append(f"  Results: {q.get('result_count', 0)}")
        if q.get("errors"):
            for e in q["errors"]:
                lines.append(f"  Error [{e.get('backend', '?')}]: {e.get('error', '')}")
        lines.append("")

    results = response.get("results", [])
    if results:
        lines.append(f"All Results ({len(results)} unique):")
        lines.append("-" * 60)
        for i, r in enumerate(results, 1):
            lines.append(f"  [{i}] {r.get('title', 'Untitled')}")
            lines.append(f"      Source: {r.get('source', '')}")
            lines.append(f"      URL: {r.get('url', '')}")
            snippet = r.get("snippet", "")
            if snippet:
                lines.append(f"      {snippet}")
            lines.append("")

    suggestions = response.get("suggestions", [])
    if suggestions:
        lines.append("Suggestions:")
        for s in suggestions:
            lines.append(f"  * {s}")
        lines.append("")

    return "\n".join(lines)


def _format_capabilities_text(caps: dict) -> str:
    """Format capabilities as human-readable text.

    Args:
        caps: The capabilities dict.

    Returns:
        Formatted string.
    """
    lines = []
    lines.append("Search Backend Capabilities")
    lines.append("=" * 40)
    for backend, available in caps.items():
        status = "Available" if available else "Unavailable"
        marker = "[+]" if available else "[-]"
        lines.append(f"  {marker} {backend}: {status}")
    lines.append("")
    lines.append(f"News aggregator path: {_get_news_aggregator_path() or 'Not found'}")
    return "\n".join(lines)


def main():
    """CLI entry point for search_router."""
    # Fix Windows console encoding for Unicode output
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if sys.stderr and hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        prog="search_router",
        description="DeepScout Unified Search Router - Route queries to search backends",
    )
    parser.add_argument(
        "--version", action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # search command
    search_parser = subparsers.add_parser(
        "search", help="Execute a routed search query",
    )
    search_parser.add_argument(
        "query", help="The search query string",
    )
    search_parser.add_argument(
        "--type", "-t", dest="dimension_type", default="general",
        choices=list(ROUTING_TABLE.keys()),
        help="Dimension type for routing (default: general)",
    )
    search_parser.add_argument(
        "--limit", "-l", type=int, default=10,
        help="Maximum results per backend (default: 10)",
    )
    search_parser.add_argument(
        "--json", dest="output_json", action="store_true",
        help="Output results as JSON",
    )

    # batch command
    batch_parser = subparsers.add_parser(
        "batch", help="Execute multiple routed searches from a JSON file",
    )
    batch_parser.add_argument(
        "json_file", help="Path to JSON file with query list",
    )
    batch_parser.add_argument(
        "--json", dest="output_json", action="store_true",
        help="Output results as JSON",
    )

    # capabilities command
    caps_parser = subparsers.add_parser(
        "capabilities", help="Check which search backends are available",
    )
    caps_parser.add_argument(
        "--json", dest="output_json", action="store_true",
        help="Output capabilities as JSON",
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Dispatch commands
    if args.command == "search":
        response = route_search(args.query, args.dimension_type, limit=args.limit)
        if args.output_json:
            print(json.dumps(response, indent=2, ensure_ascii=False))
        else:
            print(_format_results_text(response))

    elif args.command == "batch":
        json_file = args.json_file
        if not os.path.isfile(json_file):
            print(f"Error: File not found: {json_file}", file=sys.stderr)
            sys.exit(1)

        try:
            with open(json_file, "r", encoding="utf-8") as f:
                queries = json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in {json_file}: {e}", file=sys.stderr)
            sys.exit(1)
        except OSError as e:
            print(f"Error: Cannot read {json_file}: {e}", file=sys.stderr)
            sys.exit(1)

        if not isinstance(queries, list):
            print("Error: JSON file must contain a list of query objects", file=sys.stderr)
            sys.exit(1)

        response = batch_search(queries)
        if args.output_json:
            print(json.dumps(response, indent=2, ensure_ascii=False))
        else:
            print(_format_batch_text(response))

    elif args.command == "capabilities":
        caps = detect_capabilities()
        if args.output_json:
            caps_output = dict(caps)
            caps_output["news_aggregator_path"] = _get_news_aggregator_path()
            print(json.dumps(caps_output, indent=2, ensure_ascii=False))
        else:
            print(_format_capabilities_text(caps))


if __name__ == "__main__":
    main()
