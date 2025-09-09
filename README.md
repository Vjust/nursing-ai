# Overview
Ingest PDFs into VectorDB (Weaviate)
And implement a RAG system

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
