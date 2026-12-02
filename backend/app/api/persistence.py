"""HTTP transaction boundary; no success response is returned before commit."""
import logging
import os

from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .deps import REQUEST_CONTAINER, new_container
from ..infrastructure.postgres_state import PostgreSQLStateTransaction

logger = logging.getLogger('gigwork.persistence')


class PersistenceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        dsn = os.environ.get('GIGWORK_DATABASE_URL')
        if not dsn or not request.url.path.startswith('/api/'):
            return await call_next(request)
        try:
            tx = await run_in_threadpool(PostgreSQLStateTransaction.open, dsn, new_container)
        except Exception as exc:
            logger.error('Database initialization failed: %s', type(exc).__name__)
            return JSONResponse({'code': 'DATABASE_UNAVAILABLE', 'message': 'Veritabanı erişilemiyor'}, status_code=503)
        token = REQUEST_CONTAINER.set(tx.container)
        try:
            try:
                response = await call_next(request)
            except BaseException:
                await run_in_threadpool(tx.finish, False)
                raise
            try:
                await run_in_threadpool(tx.finish, response.status_code < 400)
            except Exception as exc:
                logger.error('Database transaction failed: %s', type(exc).__name__)
                return JSONResponse({'code': 'TRANSACTION_FAILED', 'message': 'İşlem kaydedilemedi'}, status_code=503)
            return response
        finally:
            REQUEST_CONTAINER.reset(token)
