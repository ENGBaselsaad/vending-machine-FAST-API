
from time import perf_counter

import jwt
from fastapi import Request

from app.core.security import decode_token


async def authentication_middleware(request: Request, call_next):
    start = perf_counter()

    request.state.claims = None

    authorization = request.headers.get("Authorization", "")
    scheme, _, token = authorization.partition(" ")

    if scheme.lower() == "bearer" and token:
        try:
            request.state.claims = decode_token(token)
        except jwt.InvalidTokenError:
            pass

    response = await call_next(request)

    response.headers["X-Process-Time"] = (
        f"{perf_counter() - start:.6f}"
    )

    return response
