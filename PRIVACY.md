# Privacy Policy

scholar-kit is a collection of skills for AI agents.
Content an agent reads during execution, including manuscript text, figures, code, and data, enters its model context.
With a hosted model, that content is sent to the configured provider; local models and individual harnesses have their own processing and retention arrangements.
Subagents may use additional configured model providers.

Beyond the model provider, skills vary in whether they send data to additional external services:

## Data exposure categories

### 1. Public API lookups only

These skills send only short identifiers or search terms to public academic APIs. No manuscript content is transmitted by these skills themselves:

- **arxiv-metadata** — sends an arXiv ID to the arXiv API (export.arxiv.org)
- **doi-bibtex** — sends a DOI to the CrossRef API (doi.org)
- **openalex** — sends search terms and your OpenAlex API key to api.openalex.org; limited no-key requests are supported. The client also sends an email as a `mailto` parameter when explicitly configured.

### 2. AI model provider only

These skills send manuscript content or figures to the model provider but make no additional external requests:

- **latex-cleanup** — the agent reads your `.tex` files
- **verify-math** — the agent reads your math expressions; SymPy runs locally
- **critique-manuscript** — the agent reads your full manuscript (by default; optionally invokes `openalex`, see below)
- **critique-figures** — the agent receives your figure images for vision analysis; programmatic checks (file format, bitmap-in-PDF) run locally
- **arxiv-prep** — the agent reads your `.tex` files to identify the main document; packaging runs locally via [arxiv-latex-cleaner](https://github.com/google-research/arxiv-latex-cleaner)
- **accessible-pdf** — the agent reads your `.tex` files to apply accessibility modifications; LuaLaTeX build runs locally

### 3. AI model provider + external services

These skills send manuscript content to the model provider and additionally query external services:

- **check-refs** — uses [bibsleuth](https://github.com/yy/bibsleuth), which queries academic databases (Semantic Scholar, CrossRef) to verify citations. When bibsleuth's LLM analysis mode is enabled, citation context may also be sent to LLM APIs (Anthropic or OpenAI) via your API keys. This mode requires explicit configuration and is not enabled by default. For Markdown reading lists, the bundled checker sends each entry's DOI to CrossRef, arXiv IDs to the arXiv API, OpenReview IDs to the OpenReview API, and book titles with first-author names to OpenLibrary, and fetches the other linked pages.

### 4. Composite skills

These skills orchestrate other skills and inherit their data exposure:

- **presubmit-checks** — invokes `latex-cleanup`, `check-refs`, and build verification. Data exposure depends on which sub-checks run (see above).
- **critique-manuscript** — model-provider-only by default. If the user opts in to literature search, it additionally invokes `openalex`.

## Per-skill summary

| Skill | Agent reads | External requests |
|-------|------------|-------------------|
| `arxiv-metadata` | arXiv ID | arXiv API |
| `doi-bibtex` | DOI | CrossRef API |
| `openalex` | Search terms | OpenAlex API |
| `accessible-pdf` | `.tex` files | None |
| `arxiv-prep` | `.tex` files | None |
| `check-refs` | `.bib` files or a Markdown reading list | Semantic Scholar, CrossRef; for Markdown: CrossRef, arXiv, OpenReview, OpenLibrary, linked pages; optionally LLM APIs |
| `critique-figures` | Figure images | None |
| `critique-manuscript` | Full manuscript | None (optionally OpenAlex) |
| `latex-cleanup` | `.tex` files | None |
| `presubmit-checks` | `.tex` and `.bib` files | Via `check-refs` |
| `verify-math` | Math expressions | None |

Please refer to each external service's own privacy policy for how they handle incoming requests.

## Contact

If you have questions about this policy, please [open an issue](https://github.com/yy/scholar-kit/issues).
