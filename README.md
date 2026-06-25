<p align="center">
  <img src="ascii-art-text (1).png" alt="CHECK.PY Logo" width="500"/>
</p>

<h1 align="center">CHECK.PY — CVE Scanner v2.0</h1>

<p align="center">
  <b>🛡️ Automated Vulnerability Scanner with Stealth Mode | 200+ CVEs | Python PoC</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0-cyan?style=for-the-badge&logo=python&logoColor=white" alt="Version"/>
  <img src="https://img.shields.io/badge/CVEs-200+-red?style=for-the-badge&logo=shield&logoColor=white" alt="CVEs"/>
  <img src="https://img.shields.io/badge/python-3.8+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/license-Educational-yellow?style=for-the-badge" alt="License"/>
</p>

---

## ⚠️ Legal Disclaimer

> [!CAUTION]
> This tool is intended **ONLY** for authorized penetration testing, bug bounty programs, and security research on systems you own or have **explicit written permission** to test. Unauthorized use violates:
> - **UU ITE No.11/2008 jo UU No.19/2016** (Indonesia)
> - **Computer Fraud and Abuse Act** (USA)
> - **Computer Misuse Act** (UK)
> - And equivalent laws worldwide.
>
> The author(s) assume **NO liability** for misuse.

---

## 📖 Overview

**CHECK.PY** is a comprehensive CVE vulnerability scanner designed for penetration testers and security researchers. It automates the process of discovering, fingerprinting, and testing web applications against **200+ known CVEs** using Python-based Proof of Concept exploits sourced from ExploitDB and GitHub.

The tool operates in **Stealth Mode** by default — randomizing request delays, rotating User-Agents, and applying WAF bypass techniques to minimize detection during authorized engagements.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🔍 **200+ CVE Modules** | Comprehensive coverage across 25+ technologies |
| 🥷 **Stealth Mode** | Random delays, UA rotation, header jitter to avoid detection |
| 🌐 **Subdomain Enumeration** | Passive enumeration via crt.sh, HackerTarget, RapidDNS, DNSDumpster |
| 🖥️ **Live Host Detection** | HTTP/HTTPS probing with concurrent workers |
| 🔎 **Technology Fingerprinting** | Auto-detect 25+ tech stacks with version extraction |
| 🛡️ **WAF Detection & Bypass** | Detects Cloudflare, Akamai, Sucuri, ModSecurity, Imperva, F5, AWS WAF, Barracuda and auto-applies bypass headers |
| ✅ **False Positive Validation** | Re-validates findings to reduce noise |
| 📊 **JSON Reporting** | Structured output with timestamps, evidence, and severity ratings |
| 🎯 **Selective CVE Scanning** | Filter specific CVEs with `--cve` flag |

---

## 🎯 Supported Technologies & CVE Coverage

<details>
<summary><b>🔻 Click to expand full technology matrix</b></summary>

| Technology | CVE Count | Severity Range |
|---|:---:|---|
| **Next.js** | 7 | Critical — High |
| **PHP Core** | 8 | Critical — High |
| **WordPress Core** | 10 | Critical — High |
| **WordPress Plugins** | 30+ | Critical — Medium |
| **Laravel** | 8 | Critical — High |
| **Symfony** | 7 | Critical — Medium |
| **Yii / Yii2** | 6 | Critical — High |
| **CodeIgniter** | 5 | Critical — High |
| **Jenkins** | 8 | Critical — High |
| **GitLab** | 7 | Critical — High |
| **Confluence** | 6 | Critical — High |
| **Jira** | 5 | Critical — Medium |
| **Apache HTTP** | 8 | Critical — Medium |
| **Apache Tomcat** | 5 | Critical — High |
| **Apache Struts** | 4 | Critical — High |
| **Apache OFBiz** | 4 | Critical — High |
| **Spring Framework** | 6 | Critical — High |
| **TeamCity** | 3 | Critical — High |
| **Drupal** | 6 | Critical — High |
| **Joomla** | 5 | Critical — High |
| **Grafana** | 4 | Critical — High |
| **Fortinet / FortiOS** | 4 | Critical — High |
| **Ivanti / Pulse Secure** | 4 | Critical — High |
| **CrushFTP** | 2 | Critical — High |
| **Django** | 5 | High — Medium |
| **Node.js / Express** | 5 | High — Medium |
| **Vite** | 3 | High |
| **Nginx** | 3 | High — Medium |

</details>

---

## 🚀 Installation

### Prerequisites

- **Python 3.8+**
- `pip` package manager

### Install Dependencies

```bash
pip install requests rich colorama
```

### Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/check-py.git
cd check-py
```

---

## 📋 Usage

### Basic Scan

```bash
python check.py -d example.com --confirm
```

### Command-Line Options

```
usage: check.py [-h] [-d DOMAIN] [--confirm] [--timeout TIMEOUT]
                [--delay-min DELAY_MIN] [--delay-max DELAY_MAX]
                [--output OUTPUT] [--skip-subdomain] [--cve CVE]
                [--list-cve] [--workers WORKERS]

Options:
  -d, --domain DOMAIN       Target domain (e.g. example.com)
  --confirm                 Confirm authorization to scan the target
  --timeout TIMEOUT         Request timeout in seconds (default: 15)
  --delay-min DELAY_MIN     Minimum delay between requests (default: 1.5s)
  --delay-max DELAY_MAX     Maximum delay between requests (default: 5.0s)
  -o, --output FILE         Output JSON report filename (default: auto-named)
  --skip-subdomain          Skip subdomain enumeration, scan domain directly
  --cve CVE_LIST            Comma-separated CVE IDs to scan
  --list-cve                List all 200+ supported CVEs
  --workers N               Max concurrent workers (default: 3)
```

### Examples

**Scan with subdomain enumeration:**
```bash
python check.py -d target.com --confirm
```

**Skip subdomain enum — scan domain directly:**
```bash
python check.py -d target.com --confirm --skip-subdomain
```

**Scan specific CVEs only:**
```bash
python check.py -d target.com --confirm --cve CVE-2024-4577,CVE-2024-23897
```

**Faster scan with more workers and less delay:**
```bash
python check.py -d target.com --confirm --workers 5 --delay-min 0.5 --delay-max 2.0
```

**Ultra-stealth mode with custom output:**
```bash
python check.py -d target.com --confirm --delay-min 3.0 --delay-max 8.0 --workers 1 -o stealth_report.json
```

**List all supported CVEs:**
```bash
python check.py --list-cve
```

---

## 🔄 Scan Workflow

```
┌─────────────────────────────────────────────────────┐
│                    CHECK.PY v2.0                     │
│              Stealth CVE Scanner                     │
└──────────────────────┬──────────────────────────────┘
                       │
          ┌────────────▼────────────┐
          │  PHASE 1: Subdomain     │
          │  Enumeration            │
          │  • crt.sh               │
          │  • HackerTarget         │
          │  • RapidDNS             │
          │  • DNSDumpster          │
          └────────────┬────────────┘
                       │
          ┌────────────▼────────────┐
          │  PHASE 2: Live Host     │
          │  Detection              │
          │  • HTTP/HTTPS probing   │
          │  • Title extraction     │
          │  • Server fingerprint   │
          └────────────┬────────────┘
                       │
          ┌────────────▼────────────┐
          │  PHASE 3: Fingerprint   │
          │  + CVE Scan             │
          │  • Tech stack detect    │
          │  • WAF detection        │
          │  • 200+ CVE modules     │
          │  • PoC validation       │
          └────────────┬────────────┘
                       │
          ┌────────────▼────────────┐
          │  PHASE 4: Reporting     │
          │  • Terminal summary     │
          │  • JSON export          │
          │  • Severity breakdown   │
          └─────────────────────────┘
```

---

## 📊 Output Format

### Terminal Output

The scanner provides real-time color-coded output:
- 🔴 `[VULNERABLE]` — Confirmed exploitable finding
- 🟡 `[UNCONFIRMED]` — Potential vulnerability (needs manual verification)

### JSON Report

```json
{
  "tool": "check.py v2.0",
  "domain": "example.com",
  "timestamp": "2026-06-25T12:00:00",
  "total": 5,
  "vulnerable": 2,
  "findings": [
    {
      "cve": "CVE-2024-4577",
      "severity": "CRITICAL",
      "tech": "php",
      "desc": "PHP-CGI Argument Injection RCE — code execution confirmed",
      "host": "https://example.com",
      "evidence": "canary_found:chk...",
      "validated": true,
      "method": "detect",
      "timestamp": "2026-06-25T12:00:00"
    }
  ]
}
```

---

## 🛡️ Stealth Mode Details

CHECK.PY implements multiple evasion techniques:

| Technique | Description |
|---|---|
| **Random Delays** | 1.5–5.0s between requests (configurable) |
| **UA Rotation** | 15 real-world User-Agent strings (Chrome, Firefox, Safari, bots) |
| **Header Jitter** | Randomized Accept, Accept-Language, Cache-Control headers |
| **WAF Bypass Headers** | Auto-injects X-Forwarded-For, X-Real-IP, X-Client-IP |
| **WAF-Specific Bypass** | Cloudflare (CF-Connecting-IP), Akamai (True-Client-IP), Sucuri |
| **Payload Encoding** | URL, double-URL, HTML entity, unicode, case alternation |

---

## 🧰 Project Structure

```
.
├── check.py            # Main CVE scanner (200+ CVEs)
├── sqli.py             # SQL Injection scanner
├── shell-plant.py      # Web shell planter
├── auto_deface.py      # Auto deface tool
├── auto_pwn.py         # Auto exploitation tool
├── wp_scan.py          # WordPress-specific scanner
├── moodle_scan.py      # Moodle LMS scanner
├── ddos.py             # DDoS testing tool
├── dork.py             # Google dork searcher
├── tools.sh            # Bash toolkit
├── config.ini          # Configuration file
├── list_cve.txt        # CVE reference list
├── logo.png            # Project logo
└── README.md           # This file
```

---

## 🔧 Architecture

The scanner is built with a modular, class-based architecture:

| Class | Purpose |
|---|---|
| `StealthSession` | HTTP client with stealth features (delay, UA rotation, header jitter) |
| `SubdomainEnumerator` | Passive subdomain discovery from multiple OSINT sources |
| `LiveHostChecker` | Concurrent HTTP/HTTPS liveness probing |
| `Fingerprinter` | Technology stack detection (25+ frameworks/servers) |
| `WAFDetector` | WAF identification and bypass header generation |
| `CVEScanner` | Core engine — 200+ CVE modules with Python PoC |
| `FalsePositiveValidator` | Finding re-validation to reduce false positives |
| `Reporter` | Terminal output and JSON report generation |

---

## 📝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/new-cve-module`)
3. Add your CVE module following the existing pattern
4. Test thoroughly on authorized targets
5. Submit a Pull Request

### Adding a New CVE Module

```python
def cve_YYYY_NNNNN(self, url, host_info, bypass_h):
    """CVE-YYYY-NNNNN - Description of the vulnerability"""
    cve = "CVE-YYYY-NNNNN"
    # Your detection / PoC logic here
    r = self.s.get(f"{url}/vulnerable/path", headers=bypass_h)
    if r and "indicator" in r.text:
        return make_finding(cve, "CRITICAL", "tech_name",
            "Description of what was found", url,
            "evidence string", True)  # True = validated
    return None
```

---

## 📜 License

This project is for **educational and authorized security testing purposes only**. Use responsibly and legally.

---

## 🙏 Credits

- CVE PoCs sourced from [ExploitDB](https://www.exploit-db.com/) and [GitHub Security Advisories](https://github.com/advisories)
- OSINT subdomain sources: [crt.sh](https://crt.sh/), [HackerTarget](https://hackertarget.com/), [RapidDNS](https://rapiddns.io/), [DNSDumpster](https://dnsdumpster.com/)

---

<p align="center">
  <b>🛡️ Stay Legal. Hack Responsibly. 🛡️</b>
</p>
