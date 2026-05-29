# Auto README Generator: AI-Powered Codebase Documentation Suite (Web UI & CLI)

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Built with FastAPI](https://img.shields.io/badge/Built%20with-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)

## Description

The Auto README Generator is a versatile, privacy-first solution designed to automate the creation of comprehensive `README.md` files for your projects. It offers both a local web-based user interface and a command-line interface, leveraging the power of Google's Gemini API to analyze your codebase.

By mounting your project directory into the container, the tool intelligently scans text-based source files (under 50KB each), builds a detailed code context, and then generates a professional, publication-ready `README.md`. This eliminates manual documentation effort, ensures consistency, and provides a quick way to get a structured overview of any project. All computation, including file scanning and API calls, occurs locally within your environment, ensuring your code never leaves your machine.

## Key Features

*   **Dual Interface**: Provides both an interactive Web UI (FastAPI-based) and a robust Command-Line Interface (CLI) for flexible usage.
*   **Privacy-First Design**: All codebase scanning and AI API interactions are performed locally within a Docker container, ensuring your source code remains private.
*   **AI-Powered Generation**: Utilizes the Google Gemini API (defaulting to `gemma-4-31b` for Web UI and `gemini-4-31b` for CLI, with other models selectable in the UI) for intelligent README content generation.
*   **Automated Codebase Scanning**: Recursively scans a designated `/workspace` directory for relevant text-based source files.
*   **Intelligent File Filtering**:
    *   Includes a comprehensive list of common text-based file extensions (e.g., `.py`, `.js`, `.md`, `.html`, `.css`, `Dockerfile`, `Makefile`).
    *   Excludes binary files and files exceeding a configurable `MAX_FILE_SIZE` (default: 50 KB).
    *   Skips common development and build directories (e.g., `.git`, `node_modules`, `venv`, `dist`, `build`, `__pycache__`).
*   **Direct README Output**: Writes the generated `README.md` file directly to the root of your mounted project `/workspace`.
*   **Web UI Specific Features**:
    *   Interactive dashboard displaying workspace status (file count, total size, API key status).
    *   Dynamic file manifest viewer showing all included source files.
    *   Integrated **Directory Explorer** to select specific subfolders within the mounted workspace.
    *   Option to provide a custom Gemini API key (overriding environment variable) for the current session.
    *   Selectable Google LLM models (e.g., `gemini-2.5-flash`, `gemini-2.5-pro`, `gemma-4-31b`).
    *   Ability to add custom instructions to guide the AI's README generation.
    *   Rich visual markdown preview and raw markdown text view.
    *   Copy-to-clipboard functionality for generated markdown.
    *   Real-time feedback and toast notifications.
    *   CORS enabled for flexible local development.
*   **CLI Specific Features**:
    *   Direct execution for automated README generation without a browser.
    *   Clear console output for scanning progress and completion status.
    *   Strict environment variable requirement for `GEMINI_API_KEY`.
*   **Dockerized Environment**: Packaged as a Docker image for easy setup and consistent execution across different environments.

## Tech Stack

| Technology        | Version / Type       | Description                                                              |
| :---------------- | :------------------- | :----------------------------------------------------------------------- |
| **Python**        | `3.11-slim`          | Core language for the application logic.                                 |
| **FastAPI**       | `>=0.100.0`          | Web framework for the UI backend and API endpoints.                      |
| **Uvicorn**       | `[standard]>=0.22.0` | ASGI server to run the FastAPI application.                              |
| **Google GenAI**  | `==0.1.0`            | Python SDK for interacting with Google's generative AI models.           |
| **Google LLMs**   | `gemma-4-31b` (Web UI default), `gemini-4-31b` (CLI default), `gemini-2.5-flash/pro`, `gemini-1.5-flash/pro` (UI options) | Large Language Models for README generation. |
| **Docker**        | Latest               | Containerization for easy setup and consistent execution.                |
| **HTML/CSS/JS**   | Standard             | Frontend for the interactive Web UI (`src/static/index.html`).           |
| **Marked.js**     | `cdn.jsdelivr.net`   | Client-side Markdown parser for UI preview.                              |
| **Git**           | Installed in Docker  | For potential future codebase metadata inspection within the container.  |

## Project Structure

```
.
├── Dockerfile                  # Defines the Docker image build process
├── requirements.txt            # Python dependencies for the project
└── src/                        # Source code directory
    ├── app.py                  # FastAPI application for the Web UI backend and API endpoints
    ├── main.py                 # Command-line interface (CLI) tool for README generation
    └── static/                 # Static assets for the Web UI
        └── index.html          # Frontend HTML, CSS, and JavaScript for the interactive Web UI
```

## Getting Started

These instructions will get you a copy of the project up and running on your local machine.

### Prerequisites

*   **Docker**: Ensure Docker is installed and running on your system.
    *   [Install Docker](https://docs.docker.com/get-docker/)
*   **Google Gemini API Key**: You will need an API key from Google AI Studio or Google Cloud.
    *   [Get an API key](https://ai.google.dev/gemini-api/docs/get-started/python)

### Installation and Workspace Mounting

1.  **Clone the repository** (or ensure you are in the directory containing the `Dockerfile` and `src/` folder).

2.  **Build the Docker image**:
    ```bash
    docker build -t auto-readme-generator .
    ```

3.  **Prepare your project directory**: Navigate to the root directory of the project for which you want to generate a README. This will be your `/workspace` mount point.

### Environment Variables Configuration

The `GEMINI_API_KEY` environment variable is **required** for the application to function.

*   **For Web UI**: You can set it as an environment variable or input it directly into the UI.
*   **For CLI**: It **must** be set as an environment variable.

```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY_HERE"
```

### Command Details to Run/Launch the Project

You can run the Auto README Generator in two modes: as a local Web UI or as a direct CLI tool.

#### 1. Launching the Web UI

This will start the FastAPI application and expose it on port `8000`.

```bash
docker run -d \
  -p 8000:8000 \
  -e GEMINI_API_KEY="${GEMINI_API_KEY}" \
  -v "$(pwd):/workspace" \
  --name auto-readme-ui \
  auto-readme-generator
```
*   `-d`: Runs the container in detached mode.
*   `-p 8000:8000`: Maps port 8000 of your host to port 8000 in the container.
*   `-e GEMINI_API_KEY="${GEMINI_API_KEY}"`: Passes your Gemini API key to the container.
*   `-v "$(pwd):/workspace"`: **Crucially**, mounts your current host directory (your project root) into the container's `/workspace` directory. This is where the tool will scan for files and write the `README.md`.
*   `--name auto-readme-ui`: Assigns a name to your container for easy management.

#### 2. Running the CLI Tool

This executes the `main.py` script directly within the container, generating the README and then exiting.

```bash
docker run --rm \
  -e GEMINI_API_KEY="${GEMINI_API_KEY}" \
  -v "$(pwd):/workspace" \
  auto-readme-generator \
  python src/main.py
```
*   `--rm`: Automatically removes the container once it exits.
*   `python src/main.py`: Overrides the default `CMD` in the Dockerfile to run the CLI script instead of the FastAPI app.

## Usage

### Using the Web UI

1.  **Start the Web UI** as described in the "Getting Started" section.
2.  **Open your browser** and navigate to `http://localhost:8000`.
3.  The UI will display the status of your mounted workspace, including the number of eligible files found.
4.  (Optional) Use the "Workspace Folder Explorer" to select a specific subfolder of your mounted project to scan.
5.  (Optional) Enter a custom Gemini API key in the "Configuration" section if you haven't set it as an environment variable or wish to override it.
6.  (Optional) Select a different Google LLM model from the dropdown.
7.  (Optional) Add any specific instructions for the AI in the "Additional Instructions" textarea.
8.  Click the **"🚀 Generate README.md"** button.
9.  The UI will show a loader, then display the generated README in a rich visual preview. You can switch to "Raw Markdown" view or copy the content to your clipboard.
10. A `README.md` file will be created or updated directly in your mounted project directory (or the selected subfolder).

### Using the CLI Tool

1.  **Ensure your `GEMINI_API_KEY` is set** as an environment variable.
2.  **Navigate to your project's root directory** in your terminal.
3.  **Run the CLI command** as described in the "Getting Started" section:
    ```bash
    docker run --rm -e GEMINI_API_KEY="${GEMINI_API_KEY}" -v "$(pwd):/workspace" auto-readme-generator python src/main.py
    ```
4.  The script will print its progress to the console.
5.  Upon completion, a `README.md` file will be created or updated in your current directory.

