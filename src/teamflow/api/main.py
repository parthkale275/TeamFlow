from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from teamflow.api.routes.tasks import router as tasks_router
from teamflow.exceptions import StorageError, TaskNotFoundError, ValidationError


app = FastAPI(
    title="TeamFlow API",
    description="A collaborative team task management API",
    version="0.1.0"
)


@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(
    request: Request,
    exc: TaskNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)}
    )

@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(StorageError)
async def storage_error_handler(request: Request, exc: StorageError):
    # Don't leak file paths to clients
    return JSONResponse(status_code=503, content={"detail": "Storage unavailable"})

    
@app.get("/")
def health_check():
    return {
        "message": "TeamFlow API is running",
        "status": "healthy"
    }


app.include_router(tasks_router)