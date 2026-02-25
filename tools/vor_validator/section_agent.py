# -*- coding: utf-8 -*-
"""
Section Agent - агент раздела для расценки
Каждый агент специализируется на своём разделе (монолит, кладка, отделка...)
"""
import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, TYPE_CHECKING
from dataclasses import dataclass, asdict
from enum import Enum

from utils import setup_logger, NotebookLMClient
from section_context import SectionContext, ContextManager
from price_resolver import PriceResolver, PriceResult
from vor_parser import VORPosition
from section_questions import get_questions_for_section

logger = setup_logger("section_agent")


class AgentStatus(Enum):
    IDLE = "idle"
    WORKING = "working"
    DONE = "done"
    ERROR = "error"


@dataclass
class PricingResult:
    """Результат расценки позиции"""
    position: VORPosition
    price: Optional[float]
    price_source: str
    confidence: float
    comments: str
    questions: List[str]


class SectionAgent:
    """
    Агент раздела для расценки позиций ВОР.
    
    Workflow:
    1. Загружает контекст раздела из NotebookLM
    2. Получает позиции своего раздела
    3. Расценивает каждую позицию
    4. Возвращает результаты + вопросы
    """
    
    def __init__(
        self,
        section: str,
        tender_id: str,
        notebook_id: str,
        nb_client: "NotebookLMClient" = None,
        pause_sec: int = 45,
    ):
        self.section = section
        self.tender_id = tender_id
        self.notebook_id = notebook_id
        self.status = AgentStatus.IDLE
        self.pause_sec = pause_sec

        # NotebookLM клиент (общий на весь тендер)
        self.nb_client = nb_client or NotebookLMClient()

        # Инициализация компонентов
        self.context = SectionContext(section, tender_id, notebook_id)
        self.price_resolver = PriceResolver(notebook_id=notebook_id)

        # Контекст из NotebookLM (загружается при process_positions)
        self.nb_context: str = ""

        self.results: List[PricingResult] = []
        self.stats = {
            "total": 0,
            "priced": 0,
            "not_found": 0,
            "questions": 0
        }
    
    def process_positions(self, positions: List[VORPosition]) -> List[PricingResult]:
        """
        Расценивает список позиций.
        
        Args:
            positions: Позиции ВОР для раздела
        
        Returns:
            Список результатов расценки
        """
        self.status = AgentStatus.WORKING
        self.results = []
        self.stats = {"total": len(positions), "priced": 0, "not_found": 0, "questions": 0}

        logger.info(f"Agent [{self.section}] processing {len(positions)} positions")

        # Шаг 0: Получить контекст раздела из NotebookLM
        self._load_nb_context()
        
        for pos in positions:
            result = self._price_position(pos)
            self.results.append(result)
            
            if result.price:
                self.stats["priced"] += 1
            else:
                self.stats["not_found"] += 1
            
            if result.questions:
                self.stats["questions"] += len(result.questions)
        
        self.status = AgentStatus.DONE
        logger.info(f"Agent [{self.section}] done: {self.stats}")
        
        return self.results
    
    def _load_nb_context(self):
        """
        Загружает контекст раздела из NotebookLM через пакетный запрос.
        Если контекст уже сохранён — использует кэш.
        """
        # Проверяем сохранённый контекст
        nb_context_dir = (
            Path(__file__).parent.parent.parent
            / "skills" / "notebooklm" / "data" / "tender_contexts"
            / self.notebook_id
        )
        section_safe = self.section.replace(" ", "_").replace("/", "-")
        context_file = nb_context_dir / f"{section_safe}.md"

        if context_file.exists():
            self.nb_context = context_file.read_text(encoding="utf-8")
            logger.info(f"[{self.section}] Loaded saved context ({len(self.nb_context)} chars)")
            return

        # Контекста нет — запрашиваем NotebookLM
        if not self.notebook_id:
            return

        logger.info(f"[{self.section}] Querying NotebookLM for context...")
        questions = get_questions_for_section(self.section)

        try:
            results = self.nb_client.ask_batch(
                notebook_id=self.notebook_id,
                questions=questions,
                pause_sec=self.pause_sec,
            )
            # Собираем контекст из ответов
            context_parts = []
            for r in results:
                if r.get("answer"):
                    context_parts.append(f"**{r['question']}**\n{r['answer']}")

            if context_parts:
                self.nb_context = "\n\n".join(context_parts)
                logger.info(f"[{self.section}] Got context: {len(self.nb_context)} chars")

                # Сохраняем для будущих запросов
                nb_context_dir.mkdir(parents=True, exist_ok=True)
                context_file.write_text(
                    f"# {self.section}\n*Загружено: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n"
                    + self.nb_context,
                    encoding="utf-8"
                )
                logger.info(f"[{self.section}] Context saved → {context_file}")
        except Exception as e:
            logger.warning(f"[{self.section}] NotebookLM context failed: {e}")

    def _price_position(self, pos: VORPosition) -> PricingResult:
        """Расценивает одну позицию"""
        questions = []
        comments = ""
        
        # Пытаемся найти цену
        price_result = self.price_resolver.resolve(
            work_name=pos.name,
            unit=pos.unit,
            section=self.section
        )
        
        if price_result.found:
            comments = f"Источник: {price_result.source.value}. {price_result.notes}"
        else:
            comments = "Цена не найдена"
            questions.append(f"Уточните цену для: {pos.name} ({pos.unit})")
        
        return PricingResult(
            position=pos,
            price=price_result.price,
            price_source=price_result.source.value,
            confidence=price_result.confidence,
            comments=comments,
            questions=questions
        )
    
    def get_summary(self) -> Dict[str, Any]:
        """Возвращает сводку работы агента"""
        return {
            "section": self.section,
            "tender_id": self.tender_id,
            "status": self.status.value,
            "stats": self.stats,
            "total_sum": sum(
                r.price * r.position.volume 
                for r in self.results 
                if r.price and r.position.volume
            )
        }
    
    def get_questions(self) -> List[str]:
        """Собирает все вопросы"""
        questions = []
        for r in self.results:
            questions.extend(r.questions)
        return questions


class AgentCoordinator:
    """
    Координатор агентов разделов.
    Распределяет работу, собирает результаты.
    """
    
    def __init__(self, tender_id: str, notebook_id: str):
        self.tender_id = tender_id
        self.notebook_id = notebook_id
        self.agents: Dict[str, SectionAgent] = {}
    
    def get_agent(self, section: str) -> SectionAgent:
        """Получает или создаёт агента раздела"""
        if section not in self.agents:
            self.agents[section] = SectionAgent(
                section=section,
                tender_id=self.tender_id,
                notebook_id=self.notebook_id
            )
        return self.agents[section]
    
    def distribute_work(self, positions: List[VORPosition]) -> Dict[str, List[VORPosition]]:
        """Распределяет позиции по разделам"""
        by_section: Dict[str, List[VORPosition]] = {}
        
        for pos in positions:
            section = pos.section or "Без раздела"
            if section not in by_section:
                by_section[section] = []
            by_section[section].append(pos)
        
        return by_section
    
    def process_all(self, positions: List[VORPosition]) -> Dict[str, Any]:
        """Обрабатывает все позиции всеми агентами"""
        distribution = self.distribute_work(positions)
        
        results = {}
        total_questions = []
        total_sum = 0
        
        for section, section_positions in distribution.items():
            agent = self.get_agent(section)
            agent_results = agent.process_positions(section_positions)
            
            results[section] = {
                "results": [asdict(r) for r in agent_results],
                "summary": agent.get_summary()
            }
            
            total_questions.extend(agent.get_questions())
            total_sum += agent.get_summary().get("total_sum", 0)
        
        return {
            "tender_id": self.tender_id,
            "sections": results,
            "total_questions": total_questions,
            "total_sum": total_sum
        }


# Тест
if __name__ == "__main__":
    from vor_parser import load_from_json
    
    # Загружаем позиции
    positions = load_from_json()[:5]
    
    # Создаём координатора
    coordinator = AgentCoordinator(
        tender_id="muza-001",
        notebook_id="nb-004"
    )
    
    # Обрабатываем
    results = coordinator.process_all(positions)
    
    print(f"Processed {len(results['sections'])} sections")
    print(f"Total questions: {len(results['total_questions'])}")
    print(f"Total sum: {results['total_sum']}")
