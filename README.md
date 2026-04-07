# Document processing service

This a simple FastAPI application that provides an endpoint for processing documents. 
It contains a few endpoints to upload documents into a database (PosrtgreSQL). Another feature of the application is ability of collecting the documents in pending status and save the aggregated information into another table for future preocessing.

## Application structure
```commandline
API <-> Service layer <-> Database
```

API: is a regular FastAPI application

Database: PostgreSQL with an asynchronous driver (asyncpg) containing two tables, `documents` and `batches`. The database manager with a connection pool was used to reuse different connections in order to reduce the burden of creating new connections for each request.

Service layer: set of asynchronous functions to work with the database. Updating/inserting logic is transactional but not idempotent at the moment. The isolation level of the transactions is default (read committed) but for batch creating we lock the ids, which should be processed.

## Run the application with Docker

```commandline
docker compose up
```

## Development

For development, we need to have:
- python 3.13+ 
- postgresql 18
- uv (https://docs.astral.sh/uv/reference/installer/)

To install the dependencies, run the following command:

```commandline
uv sync
```

Running the application:

```commandline
uv run -m src.main
```

## Testing and quality

Current test check only service layer at the moment. 
To run the tests, use the following command:

```commandline
uv run pytest tests/
```
Checking the types:

```commandline
uv run mypy --strict .
```

Code formatting:
```commandline
uv run ruff format

```

## Time consumption

It took definitely more than 3 hours to implement the application. I'd estimated the time in 6-7 hours. 

