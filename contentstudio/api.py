"""Loopback HTTP adapter for the local ContentStudio task service."""

import argparse
import sqlite3
from pathlib import Path
from typing import Annotated, Any

import uvicorn
from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException

from contentstudio.storyboard import ContentValidationError
from contentstudio.tasks import DEFAULT_DATABASE_PATH, DatabasePathError, TaskError, TaskService

IdempotencyKey = Annotated[list[str], Header(alias="Idempotency-Key", min_length=1, max_length=1)]


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    expected_revision: Annotated[int, Field(ge=0)]


class IdeationCommand(Command):
    topic: str
    language: str
    sources: list[dict[str, Any]]
    candidates: list[dict[str, Any]]


class HookSelectionCommand(Command):
    candidate_id: str
    angle: str


class StoryboardCommand(Command):
    opening: dict[str, Any]
    body: list[dict[str, Any]]


class StoryboardApprovalCommand(Command):
    storyboard_hash: str


def create_app(database_path: str | Path) -> FastAPI:
    """Create an HTTP app for the supplied local SQLite file."""
    service = TaskService(database_path)
    app = FastAPI(title="ContentStudio")

    @app.exception_handler(400)
    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _error: RequestValidationError | HTTPException) -> JSONResponse:
        return JSONResponse(status_code=422, content={"code": "invalid_request"})

    @app.exception_handler(ContentValidationError)
    async def invalid_content(_request: Request, error: ContentValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"code": error.code, "field": error.field})

    @app.exception_handler(TaskError)
    async def task_error(_request: Request, error: TaskError) -> JSONResponse:
        return JSONResponse(status_code=error.status_code, content={"code": error.code, **error.details})

    @app.exception_handler(sqlite3.Error)
    async def storage_error(_request: Request, _error: sqlite3.Error) -> JSONResponse:
        return JSONResponse(status_code=500, content={"code": "storage_failure"})

    def execute(task_id: str, operation: str, command: Command, idempotency_key: list[str]) -> dict:
        return service.execute(
            task_id,
            operation,
            command.expected_revision,
            idempotency_key[0],
            command.model_dump(exclude={"expected_revision"}),
        )

    @app.put("/tasks/{task_id}/ideation")
    def put_ideation(task_id: str, command: IdeationCommand, idempotency_key: IdempotencyKey) -> dict:
        return execute(task_id, "ideation", command, idempotency_key)

    @app.post("/tasks/{task_id}/hook-selection")
    def post_hook_selection(task_id: str, command: HookSelectionCommand, idempotency_key: IdempotencyKey) -> dict:
        return execute(task_id, "hook-selection", command, idempotency_key)

    @app.put("/tasks/{task_id}/storyboard")
    def put_storyboard(task_id: str, command: StoryboardCommand, idempotency_key: IdempotencyKey) -> dict:
        return execute(task_id, "storyboard", command, idempotency_key)

    @app.post("/tasks/{task_id}/storyboard-approval")
    def post_storyboard_approval(
        task_id: str, command: StoryboardApprovalCommand, idempotency_key: IdempotencyKey
    ) -> dict:
        return execute(task_id, "storyboard-approval", command, idempotency_key)

    @app.get("/tasks/{task_id}")
    def get_task(task_id: str) -> dict:
        return service.get_task(task_id)

    @app.get("/tasks/{task_id}/approved-storyboard")
    def get_approved_storyboard(task_id: str) -> dict:
        return service.get_approved_storyboard(task_id)

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local ContentStudio task API.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DATABASE_PATH, help="SQLite database file")
    parser.add_argument("--port", type=int, default=8000, help="Loopback TCP port")
    args = parser.parse_args()
    try:
        app = create_app(args.db)
    except DatabasePathError as error:
        parser.error(str(error))
    uvicorn.run(app, host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
