from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from teamflow.api.routes.tasks import router as tasks_router
from teamflow.exceptions import TaskNotFoundError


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


@app.get("/")
def health_check():
    return {
        "message": "TeamFlow API is running",
        "status": "healthy"
    }


app.include_router(tasks_router)