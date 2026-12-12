from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.api.routes.health import router as health_router
from app.api.routes.analysis import router as analysis_router
from app.api.routes.reply import router as reply_router
s=get_settings()
app=FastAPI(title=s.app_name,description="Evidence-first client brief analysis API",version="1.1.0",debug=s.debug)
app.add_middleware(CORSMiddleware,allow_origins=s.cors_origin_list,allow_credentials=False,allow_methods=["GET","POST","OPTIONS"],allow_headers=["*"])
app.include_router(health_router)
app.include_router(analysis_router)
app.include_router(reply_router)
@app.get("/")
async def root():
    return {"message":"BriefReady API is running","docs":"/docs","health":"/health","mode":"hybrid-ml-and-rules"}


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response
