"""
LoginX弱密码测试平台后端API主入口
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="LoginX弱密码测试平台API",
    description="用于分析和测试弱密码安全性的平台后端服务",
    version="0.1.0",
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # 前端开发服务器
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict[str, str]:
    """API根路径"""
    return {"message": "LoginX弱密码测试平台API"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """健康检查端点"""
    return {"status": "健康"}


@app.get("/api/v1/system/status")
async def system_status(include_resources: bool = False) -> dict[str, str | bool]:
    """系统状态端点"""
    status = {
        "status": "running",
        "version": "0.1.0",
        "timestamp": "2025-11-18T00:17:00Z",
        "service": "LoginX弱密码测试平台",
        "environment": "development"
    }
    
    if include_resources:
        status.update({
            "database_connected": True,
            "playwright_available": True,
            "storage_available": True
        })
    
    return status


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
