"""
Репозиторий для работы с базой данных меню.

Инкапсулирует всю работу с SQLite через SQLAlchemy.
Обеспечивает создание таблиц, управление сессиями и операции с меню.
"""

import json
import logging
from datetime import date, datetime
from typing import Dict, List, Optional

from sqlalchemy import create_engine, desc
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import settings
from database.models import Base, Menu

# Настройка логирования для модуля
logger = logging.getLogger(__name__)


class MenuRepository:
    """
    Репозиторий для работы с таблицей menu.

    Отвечает за:
    - Инициализацию подключения к базе данных
    - Создание таблиц при необходимости
    - Предоставление сессий для выполнения запросов
    - Сохранение и получение меню

    Атрибуты:
        database_url: строка подключения к базе данных (из конфигурации)
        engine: SQLAlchemy engine для управления соединением
        SessionLocal: фабрика сессий для работы с БД
    """

    def __init__(self) -> None:
        """
        Инициализация репозитория.

        Получает database_url из конфигурации (settings.database_url).
        Создает engine, фабрику сессий и таблицы в базе данных.
        """
        self.database_url = settings.DATABASE_URL

        # Создаем engine для управления соединением с БД
        connect_args = {}
        if self.database_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False

        self.engine: Engine = create_engine(
            self.database_url,
            echo=False,
            connect_args=connect_args,
        )

        # Создаем фабрику сессий, привязанную к engine
        self.SessionLocal: sessionmaker = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False,
        )

        # Создаем таблицы в базе данных, если их нет
        self._create_tables()

    def _create_tables(self) -> None:
        """
        Создание таблиц в базе данных.

        Использует метаданные Base для создания всех определенных моделей.
        Вызывается один раз при инициализации репозитория.
        Если таблицы уже существуют, ничего не делает.
        """
        Base.metadata.create_all(bind=self.engine)

    def get_session(self) -> Session:
        """
        Получение новой сессии базы данных.

        Returns:
            Session: новая сессия базы данных
        """
        return self.SessionLocal()

    def save_menu(self, menu_date: date, dishes: List[Dict]) -> bool:
        """
        Сохранение меню в базу данных.

        Если меню на указанную дату уже существует, обновляет его.
        Если не существует, создает новую запись.

        Args:
            menu_date: дата меню
            dishes: список блюд в формате словарей

        Returns:
            bool: True если сохранение успешно, False если произошла ошибка
        """
        session = self.get_session()
        try:
            dishes_json = json.dumps(dishes, ensure_ascii=False)
            now = datetime.now().isoformat()

            existing_menu = session.query(Menu).filter(
                Menu.menu_date == menu_date
            ).first()

            if existing_menu:
                existing_menu.dishes_json = dishes_json
                existing_menu.updated_at = now
                logger.info(
                    "Обновление существующего меню",
                    extra={"menu_date": str(menu_date), "dishes_count": len(dishes)}
                )
            else:
                new_menu = Menu(
                    menu_date=menu_date,
                    dishes_json=dishes_json,
                    created_at=now,
                    updated_at=now,
                )
                session.add(new_menu)
                logger.info(
                    "Сохранение нового меню",
                    extra={"menu_date": str(menu_date), "dishes_count": len(dishes)}
                )

            session.commit()
            logger.info(
                "Меню успешно сохранено",
                extra={"menu_date": str(menu_date), "dishes_count": len(dishes)}
            )
            return True

        except Exception as e:
            session.rollback()
            logger.error(
                "Ошибка при сохранении меню",
                extra={"menu_date": str(menu_date), "error": str(e)},
                exc_info=True
            )
            return False

        finally:
            session.close()

    def get_menu_by_date(self, target_date: date) -> Optional[Dict]:
        """
        Получение меню на указанную дату из базы данных.

        Args:
            target_date: дата, на которую нужно получить меню

        Returns:
            Optional[Dict]: словарь с меню или None, если меню не найдено
        """
        session = self.get_session()
        try:
            menu = session.query(Menu).filter(
                Menu.menu_date == target_date
            ).first()

            if menu is None:
                logger.info(
                    "cache_miss",
                    extra={"date": str(target_date)}
                )
                return None

            try:
                dishes = json.loads(menu.dishes_json)
            except json.JSONDecodeError as e:
                logger.error(
                    "Ошибка декодирования JSON меню",
                    extra={"date": str(target_date), "error": str(e)},
                    exc_info=True
                )
                return None

            result = {
                "date": menu.menu_date.isoformat(),
                "dishes": dishes,
                "created_at": menu.created_at,
                "updated_at": menu.updated_at,
            }

            logger.info(
                "cache_hit",
                extra={
                    "date": str(target_date),
                    "dishes_count": len(dishes),
                }
            )

            return result

        except Exception as e:
            logger.error(
                "Ошибка при получении меню",
                extra={"date": str(target_date), "error": str(e)},
                exc_info=True
            )
            return None

        finally:
            session.close()

    def get_latest_menu(self) -> Optional[Dict]:
        """
        Получение самого свежего меню из базы данных.

        Используется как fallback, когда парсер недоступен и нужно
        использовать меню за предыдущий день.

        Returns:
            Optional[Dict]: словарь с самым свежим меню или None, если база пуста
        """
        session = self.get_session()
        try:
            menu = session.query(Menu).order_by(desc(Menu.menu_date)).first()

            if menu is None:
                logger.warning(
                    "База данных пуста, свежее меню не найдено",
                    extra={"reason": "empty_database"}
                )
                return None

            try:
                dishes = json.loads(menu.dishes_json)
            except json.JSONDecodeError as e:
                logger.error(
                    "Ошибка декодирования JSON последнего меню",
                    extra={"date": str(menu.menu_date), "error": str(e)},
                    exc_info=True
                )
                return None

            result = {
                "date": menu.menu_date.isoformat(),
                "dishes": dishes,
                "created_at": menu.created_at,
                "updated_at": menu.updated_at,
            }

            logger.info(
                "Получено свежее меню",
                extra={
                    "date": str(menu.menu_date),
                    "dishes_count": len(dishes),
                }
            )

            return result

        except Exception as e:
            logger.error(
                "Ошибка при получении последнего меню",
                extra={"error": str(e)},
                exc_info=True
            )
            return None

        finally:
            session.close()


# Глобальный экземпляр репозитория для использования в других модулях
menu_repository = MenuRepository()