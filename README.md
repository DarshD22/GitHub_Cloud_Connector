# GitHub Cloud Connector

A **production-quality** FastAPI backend that exposes GitHub REST API operations as clean, typed, async endpoints.

---

## Features

| Endpoint | Method | Description |
|---|---|---|
| `/github/repos?username=` | GET | List public repos for a user |
| `/github/issues?owner=&repo=` | GET | List open issues in a repo |
| `/github/create-issue` | POST | Create a new issue |
| `/health` | GET | Health check |

- ✅ Async I/O with `httpx` + `asyncio`
- ✅ Typed request/response validation via **Pydantic v2**
- ✅ Centralised error handling (401, 404, rate-limit, 5xx)
- ✅ PAT loaded securely from `.env` — never hard-coded
- ✅ Clean modular architecture (routes → service → config)
- ✅ Auto-generated OpenAPI docs (`/docs`, `/redoc`)

---

## Project Structure

```
github-cloud-connector/
├── app/
│   ├── main.py                  # App factory & startup
│   ├── core/
│   │   └── config.py            # Pydantic Settings (env loading)
│   ├── routes/
│   │   └── github.py            # API route definitions
│   ├── services/
│   │   └── github_service.py    # GitHub REST API client
│   ├── models/
│   │   └── schemas.py           # Request / Response Pydantic models
│   └── utils/
│       └── exceptions.py        # Domain exceptions + handlers
├── .env.example                 # Environment variable template
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone & create virtual environment

```bash
git clone https://github.com/DarshD22/GitHub_Cloud_Connector.git
cd GitHub_Cloud_Connector

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Open `.env` and set your GitHub Personal Access Token:

```
GITHUB_TOKEN=ghp_your_real_token_here
```

> **Generate a PAT:** GitHub → Settings → Developer Settings → Personal Access Tokens → Fine-grained tokens 

### 4. Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Visit **http://localhost:8000/docs** for the interactive Swagger UI.

---

## Example API Requests

### Health check

```bash
curl http://localhost:8000/health
```

```json
{"status": "ok", "version": "1.0.0"}
```

---

### GET /github/repos — List public repos

```bash
curl "http://localhost:8000/github/repos?username=octocat"
```

```json
[
  {
    "id": 1296269,
    "name": "Hello-World",
    "full_name": "octocat/Hello-World",
    "description": "My first repository on GitHub!",
    "html_url": "https://github.com/octocat/Hello-World",
    "stargazers_count": 2228,
    "forks_count": 1965,
    "open_issues_count": 0,
    "language": null,
    "private": false,
    "created_at": "2011-01-26T19:01:12Z",
    "updated_at": "2024-11-11T15:23:44Z"
  }
]
```

---

### GET /github/issues — List issues in a repo

```bash
curl "http://localhost:8000/github/issues?owner=octocat&repo=Hello-World"
```

```json
[
  {
    "id": 1,
    "number": 42,
    "title": "Example issue",
    "body": "Issue body here.",
    "state": "open",
    "html_url": "https://github.com/octocat/Hello-World/issues/42",
    "user": { "login": "octocat", "html_url": "https://github.com/octocat" },
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-02T12:00:00Z"
  }
]
```

---

### POST /github/create-issue — Create an issue

```bash
curl -X POST http://localhost:8000/github/create-issue \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "your-username",
    "repo": "your-repo",
    "title": "Bug: unexpected crash on login",
    "body": "## Steps to reproduce\n1. Open the app\n2. Click Login\n3. See crash"
  }'
```

```json
{
  "id": 987654321,
  "number": 7,
  "title": "Bug: unexpected crash on login",
  "html_url": "https://github.com/your-username/your-repo/issues/7",
  "state": "open",
  "created_at": "2025-06-01T09:00:00Z"
}
```

---

### Postman

Import the following into Postman as a raw cURL or create a collection:

| Request | URL |
|---|---|
| GET repos | `GET http://localhost:8000/github/repos?username=octocat` |
| GET issues | `GET http://localhost:8000/github/issues?owner=octocat&repo=Hello-World` |
| POST create-issue | `POST http://localhost:8000/github/create-issue` with JSON body above |

No custom headers needed — the PAT is managed server-side.

---

## Error Responses

All errors return a consistent JSON structure:

```json
{
  "error": "NotFoundError",
  "detail": "The requested GitHub resource was not found.",
  "path": "http://localhost:8000/github/issues?owner=nobody&repo=ghost"
}
```

| HTTP Status | Cause |
|---|---|
| 401 | Invalid or missing GitHub PAT |
| 404 | User or repository not found |
| 422 | Request body validation failed |
| 429 | GitHub API rate limit exceeded |
| 502 | Unexpected upstream GitHub error |

---

## Running Tests

```bash
pytest -v
```

---

## Security Notes

- **Never commit your `.env` file.** Add it to `.gitignore`.
- Use a fine-grained PAT with the minimum scopes required.
- In production, inject `GITHUB_TOKEN` via a secrets manager (AWS Secrets Manager, Vault, etc.) rather than a file on disk.
- Tighten the `CORSMiddleware` `allow_origins` list before deploying publicly.
