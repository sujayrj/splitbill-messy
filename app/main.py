from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.exceptions import SplitBillError
from app.routes_expenses import router as expenses_router
from app.routes_groups import router as groups_router


def create_app() -> FastAPI:
    application = FastAPI(title="SplitBill")

    @application.exception_handler(SplitBillError)
    async def _handle_split_bill_error(request, error: SplitBillError):
        return JSONResponse(
            status_code=error.status_code, content={"detail": error.detail}
        )

    application.include_router(groups_router)
    application.include_router(expenses_router)
    return application
