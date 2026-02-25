# -*- coding: utf-8 -*-
"""
Section Context - сбор контекста раздела из NotebookLM
Используется агентами разделов для расценки
"""
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

from utils import setup_logger, NotebookLMClient

logger = setup_logger("section_context")

# Папка для хранения контекстов
CONTEXTS_DIR = Path(__file__).parent / "contexts"
CONTEXTS_DIR.mkdir(exist_ok=True)


class SectionContext:
    """
    Контекст раздела для агента.
    Содержит информацию из документации проекта.
    """
    
    def __init__(
        self,
        section: str,
        tender_id: str,
        notebook_id: str
    ):
        self.section = section
        self.tender_id = tender_id
        self.notebook_id = notebook_id
        self.context_file = CONTEXTS_DIR / f"{tender_id}_{section.replace(' ', '_')}.json"
        self.data: Dict[str, Any] = {}
        
        self._load_or_create()
    
    def _load_or_create(self):
        """Загружает существующий контекст или создаёт новый"""
        if self.context_file.exists():
            try:
                with open(self.context_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
                logger.info(f"Loaded context for {self.section}")
            except:
                self.data = self._empty_context()
        else:
            self.data = self._empty_context()
    
    def _empty_context(self) -> Dict:
        return {
            "section": self.section,
            "tender_id": self.tender_id,
            "notebook_id": self.notebook_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": None,
            "materials": [],
            "specifications": [],
            "prices": [],
            "norms": [],
            "special_conditions": [],
            "raw_answers": []
        }
    
    def save(self):
        """Сохраняет контекст"""
        self.data["updated_at"] = datetime.now().isoformat()
        with open(self.context_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved context for {self.section}")
    
    def refresh(self, client: NotebookLMClient = None):
        """Обновляет контекст из NotebookLM"""
        if not client:
            client = NotebookLMClient()
        
        logger.info(f"Refreshing context for {self.section}")
        
        # Вопросы для сбора контекста
        questions = [
            f"Какие материалы используются в разделе '{self.section}'? Перечисли с характеристиками.",
            f"Какие требования к работам в разделе '{self.section}'? Особые условия, допуски.",
            f"Какие нормы расхода указаны для раздела '{self.section}'?",
            f"Есть ли фиксированные цены в договоре для раздела '{self.section}'?",
        ]
        
        for i, question in enumerate(questions):
            try:
                answer = client.ask(self.notebook_id, question)
                if answer:
                    self.data["raw_answers"].append({
                        "question": question,
                        "answer": answer,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    # Парсинг ответа (базовый)
                    self._parse_answer(i, answer)
                    
            except Exception as e:
                logger.error(f"Question {i+1} failed: {e}")
        
        self.save()
    
    def _parse_answer(self, question_idx: int, answer: str):
        """Парсит ответ и добавляет в структуру"""
        lines = [l.strip() for l in answer.split('\n') if l.strip()]
        
        if question_idx == 0:  # Материалы
            self.data["materials"].extend(lines[:20])
        elif question_idx == 1:  # Требования
            self.data["specifications"].extend(lines[:20])
        elif question_idx == 2:  # Нормы
            self.data["norms"].extend(lines[:20])
        elif question_idx == 3:  # Цены
            self.data["prices"].extend(lines[:20])
    
    def get_summary(self) -> str:
        """Возвращает сводку контекста для агента"""
        summary = f"## Контекст раздела: {self.section}\n\n"
        
        if self.data["materials"]:
            summary += "### Материалы\n"
            for m in self.data["materials"][:10]:
                summary += f"- {m}\n"
            summary += "\n"
        
        if self.data["specifications"]:
            summary += "### Требования\n"
            for s in self.data["specifications"][:10]:
                summary += f"- {s}\n"
            summary += "\n"
        
        if self.data["norms"]:
            summary += "### Нормы расхода\n"
            for n in self.data["norms"][:10]:
                summary += f"- {n}\n"
            summary += "\n"
        
        if self.data["prices"]:
            summary += "### Цены из договора\n"
            for p in self.data["prices"][:10]:
                summary += f"- {p}\n"
        
        return summary


class ContextManager:
    """
    Управление контекстами всех разделов тендера.
    """
    
    def __init__(self, tender_id: str, notebook_id: str):
        self.tender_id = tender_id
        self.notebook_id = notebook_id
        self.contexts: Dict[str, SectionContext] = {}
    
    def get_context(self, section: str) -> SectionContext:
        """Получает или создаёт контекст раздела"""
        if section not in self.contexts:
            self.contexts[section] = SectionContext(
                section=section,
                tender_id=self.tender_id,
                notebook_id=self.notebook_id
            )
        return self.contexts[section]
    
    def refresh_all(self, sections: List[str]):
        """Обновляет контексты всех разделов"""
        client = NotebookLMClient()
        
        for section in sections:
            ctx = self.get_context(section)
            ctx.refresh(client)
    
    def list_contexts(self) -> List[str]:
        """Список доступных контекстов"""
        return [f.stem for f in CONTEXTS_DIR.glob(f"{self.tender_id}_*.json")]


# Тест
if __name__ == "__main__":
    ctx = SectionContext(
        section="Кладочные работы",
        tender_id="muza-001",
        notebook_id="nb-004"
    )
    
    print(f"Context file: {ctx.context_file}")
    print(f"Materials: {len(ctx.data['materials'])}")
    print(ctx.get_summary())
