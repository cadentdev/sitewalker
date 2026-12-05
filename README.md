# sitewalker

Crawl a website and create a structured map of its pages. Works great with your favorite AI agent!

## Requirements

- Python 3.11 or later

## Installation

```bash
pipx install sitewalker
```

## Usage

```bash
# Map all pages on a site (single-level crawl)
sitewalker example.com

# Recursive crawl of all internal pages
sitewalker example.com -r

# Collect external links
sitewalker example.com -e

# Collect external links and check their HTTP status
sitewalker example.com -e --check-external

# Recursive crawl with external link collection
sitewalker example.com -r -e

# Include images, stylesheets, and scripts in the inventory
sitewalker example.com -r -a

# Hunt broken links: non-200s summarized on stdout, with the page to fix
sitewalker example.com -r --broken-only

# Only crawl web pages (skip images, PDFs, etc.)
sitewalker example.com -r -p

# Crawl an HTTP-only site (e.g., LAN staging server)
sitewalker http://staging.lan --allow-private

# JSON output, piped straight into jq
sitewalker example.com -r --format json --output-filename - | jq '.pages[] | select(.status != 200)'

# Verbose output for debugging
sitewalker example.com -r -v

# Show the installed version
sitewalker --version
```

The target accepts a bare domain (`example.com`) or a full URL (`http://example.com`). Bare domains default to HTTPS — if the connection fails, sitewalker exits with a message to provide the full URL.

## Options

| Flag | Description | Default |
|------|-------------|---------|
| **Crawl scope** | | |
| `-r`, `--recursive` | Recursively crawl internal links | Off |
| `-a`, `--assets` | Also discover `img`/`script`/`link`/`source` assets (recorded via HEAD, never parsed) | Off |
| `-p`, `--pages` | Only crawl web pages (HTML, PHP, etc.) | Off |
| `--max-pages` | Maximum number of pages to crawl | 1000 |
| `--max-depth` | Maximum link distance from start URL (BFS) | 10 |
| **External links** | | |
| `-e`, `--external-links` | Collect external links | Off |
| `--check-external` | Check HTTP status of external links (requires `-e`) | Off |
| `--max-external-links` | Maximum external links to check with `--check-external` | 500 |
| `--domain-delay` | Minimum seconds between requests to the same external domain | 5.0 |
| **Output** | | |
| `--format {csv,json}` | Output format (see [JSON output](#json-output)) | `csv` |
| `--output-dir DIR` | Directory for output files (created if missing) | Current directory |
| `--output-filename NAME` | Base name for output files (bare name, no path); `-` writes JSON to stdout | `{domain}_{timestamp}` |
| `--broken-only` | Print a summary of non-200 URLs to stdout after the crawl | Off |
| **Requests** | | |
| `-t`, `--timeout` | Request timeout in seconds | 30 |
| `--delay` | Delay between requests in seconds (use 0 for local) | 1.0 |
| **Configuration** | | |
| `--config PATH` | Config file to load | `~/.config/sitewalker/config.toml` |
| `--no-config` | Ignore any config file | Off |
| **Safety overrides** | | |
| `--allow-private` | Allow crawling domains that resolve to private IPs | Off |
| `--ignore-robots` | Ignore robots.txt rules | Off |
| **Other** | | |
| `-v`, `--verbose` | Enable verbose/debug output | Off |
| `-V`, `--version` | Print the sitewalker version and exit | |

## Configuration

Settings that rarely change can live in a TOML config file at `~/.config/sitewalker/config.toml` (or `$XDG_CONFIG_HOME/sitewalker/config.toml`; override the location with `--config`, skip it entirely with `--no-config`). CLI flags always win over config values.

```toml
# Where output files are written when --output-dir isn't given
output_dir = "~/crawls"

# Default output format: "csv" or "json"
format = "csv"

# Replaces the built-in extension set used by -p/--pages.
# Include "" to keep treating extension-less URLs and directories as pages.
page_extensions = ["", "html", "htm", "php", "story"]
```

Recognized keys: `output_dir`, `page_extensions`, `format`. Unknown keys are an error, so typos fail loudly instead of being ignored.

## Output

Results are saved to a CSV file named `{domain}_{timestamp}.csv` in the current directory. Use `--output-dir` to write elsewhere (the directory is created if needed) and `--output-filename` to replace the generated name:

```bash
sitewalker example.com -r -e --output-dir ~/crawls --output-filename acme-audit
# → ~/crawls/acme-audit.csv and ~/crawls/acme-audit_external_links.csv
```

`--output-filename` must be a bare name — the directory always comes from `--output-dir`. Columns:

- **URL** — the page URL
- **Title** — the page's `<title>` tag content
- **Status Code** — HTTP response status
- **Found On** — the page where this URL was first discovered (empty for the start URL). For a broken link, this is the page to fix.
- **Kind** — `page` (fetched and parsed for links) or `asset` (recorded only, when `-a` is used).

URLs discovered beyond `--max-depth` are included as rows with title `skipped: max_depth` and an empty status code, so nothing the crawler saw is invisible in the output. Use `--broken-only` to print a summary of every non-200 URL (with its Found On page) to stdout at the end of the run.

When using `-e`, external links are additionally saved to `{domain}_{timestamp}_external_links.csv`. The internal pages CSV is always generated. With `--check-external`, the external links CSV includes a Status Code column.

### JSON output

`--format json` writes a single `{domain}_{timestamp}.json` file instead of the CSVs. `--output-filename -` sends it to stdout (logs stay on stderr), so it can be piped into `jq` or another script. It cannot be combined with `--broken-only`, which also prints to stdout.

```json
{
  "sitewalker_version": "0.5.0",
  "target": "https://example.com",
  "generated_at": "2026-12-05T18:30:00+00:00",
  "options": {"recursive": true, "max_pages": 1000, "max_depth": 10, "...": "..."},
  "counts": {"results": 2, "visited": 1, "external_links": 1},
  "pages": [
    {"url": "https://example.com", "title": "Home", "status": 200, "found_on": null, "kind": "page"},
    {"url": "https://example.com/deep", "title": "skipped: max_depth", "status": null,
     "found_on": "https://example.com", "kind": "page"}
  ],
  "external_links": [{"url": "https://other.org/", "status": 404}]
}
```

`pages` holds the same rows as the CSV. Values that are absent are `null` rather than empty: `status` for rows never fetched, and `found_on` for the start URL. `external_links` appears only with `-e`, and its `status` is `null` unless `--check-external` was used. JSON values are escaped by the JSON encoder, so the CSV formula-injection prefixing is not applied.

## Security

- **SSRF protection**: Domains that resolve to private/reserved IP addresses are blocked by default. The check runs on every request and on every redirect hop (pages, assets, robots.txt and external link checks), so a redirect to a loopback, private or cloud-metadata address is refused rather than followed. Use `--allow-private` to override for legitimate internal use.
- **Internal links**: A URL is internal only if its host is the target domain or a subdomain of it. Look-alike hosts such as `example.com.evil.net` are treated as external.
- **robots.txt**: Respected by default. Use `--ignore-robots` to override.
- **CSV injection**: Output values are sanitized to prevent spreadsheet formula injection.
- **Crawl limits**: Recursive crawls are bounded by `--max-pages` and `--max-depth` to prevent resource exhaustion.

## Roadmap

- `--format json` — JSON output format
- `--check-alt` — alt text auditing for the image inventory (`-a` covers the inventory itself)

## License

MIT
