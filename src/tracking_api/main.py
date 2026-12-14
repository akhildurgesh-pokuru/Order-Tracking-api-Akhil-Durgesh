from fastapi import FastAPI
from tracking_api import __version__

app = FastAPI(
    title="fast api application",
    description="To learn creating restful api's",
    version=__version__,
)

@app.get("/health")
async def check_health():
    return {
        "The application is running fine with zero health erros"
    }
