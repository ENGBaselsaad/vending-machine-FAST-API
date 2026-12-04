from fastapi import HTTPException


def fail(code, message, status=409, **details):
    raise HTTPException(status, detail={"code": code, "message": message, "details": details},
                        headers={"WWW-Authenticate": "Bearer"} if status == 401 else None)
