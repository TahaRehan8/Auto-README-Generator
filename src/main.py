"""
Auto ReadMe Generator — Privacy-First CLI Tool
Scans a local codebase mounted at /workspace, builds context from all
text-based source files (< 50 KB), and generates a professional README.md
using the Gemini 2.5 Flash model via the google-genai SDK.
"""

import os
import sys
import pathlib
import mimetypes

from google import genai
from google.genai import types

# ──────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────
WORKSPACE_DIR = pathlib.Path("/workspace")
MAX_FILE_SIZE = 50 * 1024  # 50 KB
MODEL_ID = "gemini-4-31b"

# Common text-based source file extensions to include
TEXT_EXTENSIONS: set[str] = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".kt", ".kts",
    ".go", ".rs", ".rb", ".php", ".c", ".cpp", ".h", ".hpp",
    ".cs", ".swift", ".m", ".mm", ".scala", ".clj", ".ex", ".exs",
    ".erl", ".hs", ".lua", ".r", ".R", ".jl", ".dart", ".v", ".zig",
    ".sql", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat", ".cmd",
    ".html", ".htm", ".css", ".scss", ".sass", ".less",
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".xml", ".svg", ".graphql", ".gql", ".proto",
    ".md", ".mdx", ".txt", ".rst", ".tex", ".adoc",
    ".dockerfile", ".dockerignore", ".gitignore", ".env.example",
    ".editorconfig", ".eslintrc", ".prettierrc",
    ".tf", ".hcl", ".nix", ".cmake",
    "Makefile", "Dockerfile", "Jenkinsfile", "Procfile",
    "Gemfile", "Rakefile", "Vagrantfile", "Taskfile",
}

# Directories to always skip
SKIP_DIRS: set[str] = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "env", ".env", ".tox", ".mypy_cache", ".pytest_cache",
    "dist", "build", ".next", ".nuxt", "target", "out",
    ".idea", ".vscode", ".eggs", "*.egg-info",
    "vendor", "bower_components", "coverage",
}


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────
def _is_text_file(path: pathlib.Path) -> bool:
    """Return True if the file is likely a text-based source file."""
    # Check by exact filename (Makefile, Dockerfile, etc.)
    if path.name in TEXT_EXTENSIONS:
        return True
    # Check by extension
    if path.suffix.lower() in TEXT_EXTENSIONS:
        return True
    # Fallback: use mimetypes
    mime, _ = mimetypes.guess_type(str(path))
    if mime and mime.startswith("text/"):
        return True
    return False


def collect_files(root: pathlib.Path) -> list[dict[str, str]]:
    """
    Walk *root* and collect all text-based source files under MAX_FILE_SIZE.
    Returns a list of dicts with 'path' (relative) and 'content' keys.
    """
    files: list[dict[str, str]] = []

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune skipped directories in-place so os.walk doesn't descend
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
        ]

        for fname in sorted(filenames):
            fpath = pathlib.Path(dirpath) / fname

            # Skip files that are too large
            try:
                if fpath.stat().st_size > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue

            if not _is_text_file(fpath):
                continue

            try:
                content = fpath.read_text(encoding="utf-8", errors="replace")
            except (OSError, UnicodeDecodeError):
                continue

            relative = fpath.relative_to(root)
            files.append({"path": str(relative), "content": content})

    return files


def build_context(files: list[dict[str, str]]) -> str:
    """Format collected files into a single context string for the LLM."""
    parts: list[str] = []
    parts.append(f"# Codebase Overview — {len(files)} file(s)\n")

    for f in files:
        parts.append(f"## File: `{f['path']}`")
        parts.append(f"```\n{f['content']}\n```\n")

    return "\n".join(parts)


# ──────────────────────────────────────────────────────────────────────
# Prompt
# ──────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """\
You are an expert technical writer and open-source maintainer.
Given the full source code of a project, produce a **professional, 
publication-ready README.md** in Markdown.

Follow this structure strictly:
1. **Project Title** — Derive a clear, descriptive title.
2. **Badges** (optional) — Suggest relevant shields.io badges if applicable.
3. **Description** — A concise, compelling summary of what the project does.
4. **Features** — Bullet list of key features / capabilities.
5. **Tech Stack** — Languages, frameworks, and tools used.
6. **Project Structure** — A file-tree overview of the most important files.
7. **Getting Started**
   - Prerequisites
   - Installation
   - Configuration / Environment Variables
   - Running the project
8. **Usage** — Example commands, API endpoints, or screenshots placeholders.
9. **Contributing** — Brief contribution guidelines.
10. **License** — Suggest a license section (default to MIT if none detected).

Rules:
- Output **only** valid Markdown — no commentary outside the README.
- Infer project purpose, stack, and usage purely from the source code.
- Keep it professional, concise, and well-formatted.
- Do NOT fabricate features that are not present in the code.
"""

USER_PROMPT_TEMPLATE = """\
Analyze the following codebase and generate a complete README.md.

{context}
"""


# ──────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────
def main() -> None:
    # 1. Validate API key
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("❌ ERROR: GEMINI_API_KEY environment variable is not set.")
        print("   Export it before running:  export GEMINI_API_KEY='your-key'")
        sys.exit(1)

    # 2. Validate workspace
    if not WORKSPACE_DIR.is_dir():
        print(f"❌ ERROR: Workspace directory not found at {WORKSPACE_DIR}")
        sys.exit(1)

    # 3. Collect source files
    print(f"📂 Scanning {WORKSPACE_DIR} for source files …")
    files = collect_files(WORKSPACE_DIR)

    if not files:
        print("⚠️  No text-based source files found under 50 KB. Nothing to do.")
        sys.exit(1)

    print(f"✅ Found {len(files)} file(s). Building context …")

    # 4. Build context
    context = build_context(files)
    user_prompt = USER_PROMPT_TEMPLATE.format(context=context)

    # 5. Call Gemini
    print(f"🤖 Sending context to {MODEL_ID} …")
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=MODEL_ID,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.4,
            max_output_tokens=8192,
        ),
    )

    readme_content = response.text
    if not readme_content:
        print("❌ ERROR: Received an empty response from the model.")
        sys.exit(1)

    # 6. Strip markdown code fences if the model wraps its output
    readme_content = readme_content.strip()
    if readme_content.startswith("```markdown"):
        readme_content = readme_content[len("```markdown"):].strip()
    if readme_content.startswith("```md"):
        readme_content = readme_content[len("```md"):].strip()
    if readme_content.startswith("```"):
        readme_content = readme_content[3:].strip()
    if readme_content.endswith("```"):
        readme_content = readme_content[:-3].strip()

    # 7. Write README.md
    output_path = WORKSPACE_DIR / "README.md"
    output_path.write_text(readme_content, encoding="utf-8")
    print(f"📝 README.md written to {output_path}")
    print("✨ Done!")


if __name__ == "__main__":
    main()
