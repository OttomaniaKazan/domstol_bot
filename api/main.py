"""
FastAPI приложение для сервиса рекомендаций.

Предоставляет HTTP API для взаимодействия с RecommendationService.
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from api.schemas import RecommendRequest, RecommendResponse
from config.settings import settings
from services.recommendation_service import RecommendationService

# Настройка логирования
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# Глобальный экземпляр сервиса
recommendation_service: RecommendationService = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Контекст жизненного цикла приложения.

    Выполняется при запуске и остановке приложения.
    """
    # Startup
    global recommendation_service
    logger.info("Starting up application...")
    recommendation_service = RecommendationService()
    logger.info("Application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")


# Создание FastAPI приложения
app = FastAPI(
    title="Menu Recommender API",
    description="API для получения рекомендаций блюд из меню столовой",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """
    Корневой эндпоинт для проверки работоспособности.
    """
    return {
        "status": "ok",
        "message": "Menu Recommender API is running",
        "version": "1.0.0",
    }


@app.get("/health")
async def health_check():
    """
    Эндпоинт для проверки здоровья приложения.
    Используется для мониторинга и load balancer.
    """
    return {
        "status": "healthy",
        "service": "menu_recommender",
    }


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(request: RecommendRequest):
    """
    Эндпоинт для получения рекомендаций блюд.

    Принимает текстовый запрос пользователя и возвращает рекомендации
    на основе актуального меню столовой.

    Args:
        request: объект RecommendRequest с полем query

    Returns:
        RecommendResponse: объект с рекомендациями

    Raises:
        HTTPException: 500 при внутренней ошибке
    """
    start_time = time.time()
    
    logger.info(
        "recommend_endpoint_called",
        extra={
            "query": request.query,
            "query_length": len(request.query),
        }
    )

    try:
        # Вызываем сервис
        result = recommendation_service.process_request(request.query)

        # Формируем ответ
        response = RecommendResponse(
            status="success" if result["success"] else "fallback",
            dishes=result["dishes"],
            total_price=result["total_price"],
            message=result["message"],
        )

        duration_ms = int((time.time() - start_time) * 1000)
        logger.info(
            "recommend_endpoint_success",
            extra={
                "status": response.status,
                "dishes_count": len(response.dishes),
                "duration_ms": duration_ms,
            }
        )

        return response

    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        logger.error(
            "recommend_endpoint_error",
            extra={
                "error": str(e),
                "duration_ms": duration_ms,
            },
            exc_info=True,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}",
        )