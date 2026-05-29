import os
import pathlib
import mimetypes
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from google import genai
from google.genai import types

# Initialize FastAPI app
app = FastAPI(title="Auto README Generator UI", version="1.0.0")

# Enable CORS for local development flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WORKSPACE_DIR = pathlib.Path("/workspace")
MAX_FILE_SIZE = 50 * 1024  # 50 KB
MODEL_ID = "gemma-4-31b"

# Common text-based source extensions
TEXT_EXTENSIONS = {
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

SKIP_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    "env", ".env", ".tox", ".mypy_cache", ".pytest_cache",
    "dist", "build", ".next", ".nuxt", "target", "out",
    ".idea", ".vscode", ".eggs", "*.egg-info",
    "vendor", "bower_components", "coverage",
}

# ──────────────────────────────────────────────────────────────────────
# Models
# ──────────────────────────────────────────────────────────────────────
class GenerationRequest(BaseModel):
    custom_api_key: Optional[str] = None
    custom_instructions: Optional[str] = None
    workspace_path: Optional[str] = None
    model_id: Optional[str] = None


# ──────────────────────────────────────────────────────────────────────
# Codebase scanning logic
# ──────────────────────────────────────────────────────────────────────
def _is_text_file(path: pathlib.Path) -> bool:
    if path.name in TEXT_EXTENSIONS:
        return True
    if path.suffix.lower() in TEXT_EXTENSIONS:
        return True
    mime, _ = mimetypes.guess_type(str(path))
    if mime and mime.startswith("text/"):
        return True
    return False


def collect_files(root: pathlib.Path) -> list[dict]:
    files = []
    if not root.is_dir():
        return files

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune folders in-place
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]

        for fname in sorted(filenames):
            fpath = pathlib.Path(dirpath) / fname
            try:
                size = fpath.stat().st_size
                if size > MAX_FILE_SIZE:
                    continue
            except OSError:
                continue

            if not _is_text_file(fpath):
                continue

            try:
                content = fpath.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue

            relative = fpath.relative_to(root)
            files.append({
                "path": str(relative),
                "size": size,
                "content": content
            })
    return files


# ──────────────────────────────────────────────────────────────────────
# Endpoint Routes
# ──────────────────────────────────────────────────────────────────────
@app.get("/")
def serve_ui():
    """Serves the main application landing page."""
    ui_path = pathlib.Path(__file__).parent / "static" / "index.html"
    if not ui_path.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found.")
    return FileResponse(ui_path)


@app.get("/api/status")
def get_status(path: Optional[str] = None):
    """Inspects workspace state and environment setup."""
    has_env_key = bool(os.environ.get("GEMINI_API_KEY"))
    target_path = pathlib.Path(path) if path else WORKSPACE_DIR
    workspace_exists = target_path.is_dir()
    
    files = collect_files(target_path) if workspace_exists else []
    
    return {
        "workspace_path": str(target_path),
        "workspace_exists": workspace_exists,
        "total_files": len(files),
        "total_size_bytes": sum(f["size"] for f in files),
        "has_env_key": has_env_key
    }


@app.get("/api/files")
def get_files(path: Optional[str] = None):
    """Returns absolute manifest of scanned target source files."""
    target_path = pathlib.Path(path) if path else WORKSPACE_DIR
    if not target_path.is_dir():
        raise HTTPException(status_code=400, detail="Workspace directory not available.")
    
    scanned = collect_files(target_path)
    # Exclude raw file content in this general listing endpoint to keep payloads light
    manifest = []
    for f in scanned:
        manifest.append({
            "path": f["path"],
            "size": f["size"],
            "extension": pathlib.Path(f["path"]).suffix
        })
    return manifest


@app.get("/api/directories")
def get_directories(root: Optional[str] = None):
    """List details and subdirectories of the given root path for directory explorer."""
    target_path = pathlib.Path(root) if root else WORKSPACE_DIR
    if not target_path.is_dir():
        # Fallback to WORKSPACE_DIR if custom path is invalid
        target_path = WORKSPACE_DIR
        
    try:
        # Safe parent path extraction
        parent_path = str(target_path.parent) if target_path != target_path.parent else None
        
        directories = []
        for item in sorted(target_path.iterdir()):
            if item.is_dir() and item.name not in SKIP_DIRS and not item.name.startswith("."):
                directories.append({
                    "name": item.name,
                    "path": str(item.resolve())
                })
                
        return {
            "current_path": str(target_path.resolve()),
            "parent_path": parent_path,
            "directories": directories
        }
    except Exception as e:
        return {
            "current_path": str(target_path.resolve()),
            "parent_path": None,
            "directories": [],
            "error": str(e)
        }




@app.post("/api/generate")
def generate_readme(req: GenerationRequest):
    """Generates and writes a professional README directly to the workspace."""
    # Resolve API Key: prioritize custom user key from UI session, fall back to environment
    api_key = (req.custom_api_key or "").strip() or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=400, 
            detail="Gemini API Key is required. Please set it as GEMINI_API_KEY environment variable or input it in the UI."
        )

    target_path = pathlib.Path(req.workspace_path) if req.workspace_path else WORKSPACE_DIR
    if not target_path.is_dir():
        raise HTTPException(status_code=400, detail="Workspace directory not found.")

    files = collect_files(target_path)
    if not files:
        raise HTTPException(status_code=400, detail="No valid text-based code files found under 50KB.")

    # 1. Build codebase context
    context_parts = ["# Codebase Overview\n"]
    for f in files:
        context_parts.append(f"## File: `{f['path']}`\n```\n{f['content']}\n```\n")
    context_str = "\n".join(context_parts)

    # 2. Refined system instruction
    system_prompt = f"""\
You are an expert technical writer and open-source software maintainer.
Analyze the provided codebase and generate a comprehensive, publication-ready README.md file in markdown.

Follow this standard structure strictly:
1. **Project Title**: A professional title derived from codebase context.
2. **Badges**: Standard/suggested shields.io badges if applicable.
3. **Description**: Concise overview explaining what the project is, the problem it solves, and why it is useful.
4. **Key Features**: Comprehensive bullet list of features directly derived from the source files. Do not hallucinate features.
5. **Tech Stack**: Visual tabular or list overview of technologies, frameworks, and versions.
6. **Project Structure**: Clean layout tree of key source files and what they represent.
7. **Getting Started**:
   - Prerequisites
   - Precise installation and workspace mounting instructions
   - Environment variables configuration
   - Command details to run/launch the project
8. **Usage**: Actionable code snippet examples or quick tutorial based on the source code.
9. **License**: A standard license section (MIT default).

Additional Instructions:
{req.custom_instructions or "None"}

Rules:
- Produce ONLY clean markdown output. No conversational greetings or commentary.
- Be highly precise and base information strictly on the codebase.
"""

    # 3. Request generation from Gemini SDK
    try:
        client = genai.Client(api_key=api_key)
        user_prompt = f"Analyze this codebase and write the README.md.\n\n{context_str}"
        model_to_use = (req.model_id or "").strip() or MODEL_ID
        
        response = client.models.generate_content(
            model=model_to_use,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.3,
                max_output_tokens=8192,
            ),
        )
        
        readme_text = response.text
        if not readme_text:
            raise HTTPException(status_code=500, detail="Received empty response from Gemini API.")
            
        # Clean markdown wrappers if model returned them
        readme_text = readme_text.strip()
        if readme_text.startswith("```markdown"):
            readme_text = readme_text[len("```markdown"):].strip()
        elif readme_text.startswith("```md"):
            readme_text = readme_text[len("```md"):].strip()
        elif readme_text.startswith("```"):
            readme_text = readme_text[3:].strip()
            
        if readme_text.endswith("```"):
            readme_text = readme_text[:-3].strip()

        # 4. Save directly back to workspace README.md
        output_path = target_path / "README.md"
        output_path.write_text(readme_text, encoding="utf-8")
        
        return {
            "success": True,
            "saved_to": str(output_path),
            "readme": readme_text
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gemini API generation failed: {str(e)}")

