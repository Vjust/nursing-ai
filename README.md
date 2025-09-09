# Overview
Ingest PDFs into VectorDB (Weaviate)
And implement a RAG system

## Environment setup
For local execution, copy `.env_example` to `.env` in each folder (e.g., `fastapi/`, `react-frontend/`) and fill in the required values.

# Install dependencies
## Backend dependencies

Create a new virtual env
`python3 -m venv .venv`

`source .venv/bin/activate`

`pip install -r requirements.txt`

## front-end dependencies
cd to front-end folder,

`npm i`

# Local execution of front-end and backend

## Fast API local execution:
To run fastapi backend :

`uvicorn api:app --reload`



## To run React front-end:


`npm run dev`


## view in browser
follow port number from terminal and browse to http://localhost:<port>

# Pre-commit setup (recommended for all contributors)

Pre-commit helps enforce code quality and prevent accidental commits of secrets or large files. To set up pre-commit:

1. Install pre-commit (if not already installed):
	```bash
	pip install pre-commit
	```
2. Install the git hook in your local repo:
	```bash
	pre-commit install
	```
3. (Optional) Run all hooks on all files:
	```bash
	pre-commit run --all-files
	```

Pre-commit will now automatically check your code before each commit. If any issues are found, fix them and re-stage the files before committing again.
