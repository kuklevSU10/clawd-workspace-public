# -*- coding: utf-8 -*-
"""
NotebookLM Persistent Session Manager

Держит браузер открытым между вопросами.
Один ноутбук → открыть один раз → N вопросов подряд → закрыть явно.

Использование:
    session = NotebookLMSession()
    session.open("nb-003")
    ans1 = session.ask("Какие разделы?")
    ans2 = session.ask("Какие объёмы монолита?")
    session.close()

    # Или как context manager:
    with NotebookLMSession() as s:
        s.open("nb-003")
        answers = s.ask_batch(["вопрос1", "вопрос2"], pause_sec=45)
"""

import sys
import time
import json
from pathlib import Path
from typing import Optional, List, Dict

# Add scripts dir to path
sys.path.insert(0, str(Path(__file__).parent))

from patchright.sync_api import sync_playwright, Playwright, BrowserContext, Page
from browser_utils import BrowserFactory, StealthUtils
from notebook_manager import NotebookLibrary
from auth_manager import AuthManager
from config import (
    QUERY_INPUT_SELECTORS,
    RESPONSE_SELECTORS,
    LOADING_SELECTORS,
    QUERY_TIMEOUT_SECONDS,
    STABILIZATION_SECONDS,
    POLL_INTERVAL_SECONDS,
    MIN_STABLE_CHECKS,
)

# Дефолтная пауза между вопросами (rate limit)
DEFAULT_PAUSE_SEC = 10


class NotebookLMSession:
    """
    Постоянная сессия NotebookLM.
    Браузер открывается один раз и живёт до явного close().
    """

    def __init__(self, headless: bool = True, pause_sec: int = DEFAULT_PAUSE_SEC):
        self.headless = headless
        self.pause_sec = pause_sec

        self._playwright: Optional[Playwright] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._current_notebook_id: Optional[str] = None
        self._current_notebook_url: Optional[str] = None
        self._library = NotebookLibrary()
        self._question_count = 0

    # ------------------------------------------------------------------ #
    #  Lifecycle
    # ------------------------------------------------------------------ #

    # CDP endpoint для clawd-браузера (уже запущен с --remote-debugging-port=18800)
    CDP_ENDPOINT = "http://localhost:18800"  # Из config.CLAWD_BROWSER_CDP

    def start(self):
        """Подключается к существующему clawd-браузеру через CDP."""
        if self._playwright is not None:
            return  # Уже подключён

        self._playwright = sync_playwright().start()

        try:
            # Подключаемся к уже запущенному clawd-браузеру
            browser = self._playwright.chromium.connect_over_cdp(self.CDP_ENDPOINT)
            # Берём первый контекст или создаём новый
            if browser.contexts:
                self._context = browser.contexts[0]
            else:
                self._context = browser.new_context()
            print(f"[Session] Connected to clawd browser via CDP ({self.CDP_ENDPOINT})", flush=True)
        except Exception as e:
            print(f"[Session] CDP failed ({e}), launching own browser...", flush=True)
            # Fallback: запускаем собственный браузер
            self._context = BrowserFactory.launch_persistent_context(
                self._playwright, headless=self.headless
            )

        # Берём первую вкладку или открываем новую
        self._page = self._context.pages[0] if self._context.pages else self._context.new_page()
        print("[Session] Browser ready", flush=True)

    def open(self, notebook_id: str) -> bool:
        """
        Открывает/переключается на ноутбук.
        Если тот же ноутбук уже открыт — просто возвращает True.
        """
        if self._playwright is None:
            self.start()

        notebook = self._library.get_notebook(notebook_id)
        if not notebook:
            print(f"[Session] Notebook '{notebook_id}' not found", flush=True)
            return False

        url = notebook["url"]

        # Уже открыт нужный ноутбук?
        if self._current_notebook_url == url and self._page:
            current_url = self._page.url
            if notebook_id in current_url or url in current_url:
                print(f"[Session] Already on {notebook['name']}", flush=True)
                return True

        print(f"[Session] Opening: {notebook['name']}", flush=True)
        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        except Exception as e:
            print(f"[Session] Navigation warning: {e}", flush=True)

        time.sleep(5)

        # Проверяем редирект на логин
        if "accounts.google.com" in self._page.url:
            print("[Session] Redirected to login!", flush=True)
            return False

        self._current_notebook_id = notebook_id
        self._current_notebook_url = url
        self._question_count = 0
        print(f"[Session] Ready. URL: {self._page.url}", flush=True)
        return True

    def close(self):
        """Отключается от браузера (НЕ закрывает clawd-браузер)."""
        # НЕ закрываем context/browser — clawd-браузер должен оставаться открытым
        # Просто останавливаем playwright
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

        self._context = None
        self._page = None
        self._current_notebook_id = None
        self._current_notebook_url = None
        print("[Session] Disconnected (clawd browser stays open)", flush=True)

    # ------------------------------------------------------------------ #
    #  Asking
    # ------------------------------------------------------------------ #

    def ask(self, question: str, pause_before: bool = True) -> Optional[str]:
        """
        Задаёт один вопрос открытому ноутбуку.
        Не закрывает браузер после вопроса.

        Args:
            question: Текст вопроса
            pause_before: Делать паузу перед вопросом (rate limit)?
                          Первый вопрос — пауза не нужна.
        Returns:
            Текст ответа или None при ошибке
        """
        if self._page is None or self._current_notebook_url is None:
            raise RuntimeError("Session: ноутбук не открыт. Вызови open() сначала.")

        # Rate limit пауза (кроме первого вопроса)
        if pause_before and self._question_count > 0:
            print(f"[Session] Pause {self.pause_sec}s (rate limit)...", flush=True)
            time.sleep(self.pause_sec)

        print(f"[Session] Q{self._question_count + 1}: {question[:60]}...", flush=True)

        # Находим textarea
        input_selector = None
        for selector in QUERY_INPUT_SELECTORS:
            try:
                el = self._page.wait_for_selector(selector, timeout=30_000, state="visible")
                if el:
                    input_selector = selector
                    break
            except Exception:
                continue

        if not input_selector:
            print("[Session] Could not find query input", flush=True)
            return None

        # Вводим вопрос через нативные JS события (работает с Angular в CDP)
        self._page.click(input_selector)
        time.sleep(0.3)

        # Для Angular/CDP: устанавливаем значение через нативный setter + события
        self._page.evaluate("""({selector, text}) => {
            const el = document.querySelector(selector);
            if (!el) return;
            const setter = Object.getOwnPropertyDescriptor(
                window.HTMLTextAreaElement.prototype, 'value'
            ).set;
            setter.call(el, text);
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            el.dispatchEvent(new KeyboardEvent('keyup', { bubbles: true }));
        }""", {"selector": input_selector, "text": question})
        time.sleep(0.5)

        # Проверяем что текст попал
        actual = self._page.evaluate(f"document.querySelector('{input_selector}')?.value || ''")
        print(f"  [*] Input value: {actual[:50]!r}", flush=True)

        # Отправляем — сначала пробуем кнопку Send, потом Enter
        sent = False
        send_selectors = [
            "button[aria-label*='Send']",
            "button[aria-label*='Отправить']",
            "button[type='submit']",
            ".send-button",
            "button.submit",
            "mat-icon-button[aria-label*='send']",
        ]
        for btn_sel in send_selectors:
            try:
                btn = self._page.query_selector(btn_sel)
                if btn and btn.is_enabled():
                    btn.click()
                    sent = True
                    print(f"  [*] Sent via button: {btn_sel}", flush=True)
                    break
            except Exception:
                continue

        if not sent:
            # Fallback: Enter на textarea
            self._page.keyboard.press("Enter")
            sent = True
            print("  [*] Sent via Enter", flush=True)

        StealthUtils.random_delay(800, 1500)

        # Ждём ответ
        answer = self._wait_for_answer()

        if answer:
            self._question_count += 1
            print(f"[Session] Got answer ({len(answer)} chars)", flush=True)
        else:
            print("[Session] No answer received", flush=True)

        return answer

    def ask_batch(
        self,
        questions: List[str],
        pause_sec: int = None,
        save_section: str = None,    # Если указан — автосохраняет диалог
        save_overwrite: bool = False,
    ) -> List[Dict]:
        """
        Задаёт список вопросов подряд одному ноутбуку.

        Args:
            questions: Список вопросов
            pause_sec: Пауза между вопросами (по умолчанию self.pause_sec)

        Returns:
            List[{"question": ..., "answer": ..., "ok": bool}]
        """
        pause = pause_sec if pause_sec is not None else self.pause_sec
        results = []

        for i, question in enumerate(questions):
            pause_before = (i > 0)  # Первый без паузы
            if pause_before:
                print(f"[Session] Pause {pause}s before Q{i+1}...", flush=True)
                time.sleep(pause)

            answer = self.ask(question, pause_before=False)
            results.append({
                "question": question,
                "answer": answer,
                "ok": answer is not None,
            })

        # Автосохранение диалога по разделу
        if save_section and self._current_notebook_id:
            try:
                from save_dialog import save_section_dialog
                nb = self._library.get_notebook(self._current_notebook_id)
                nb_name = nb["name"] if nb else self._current_notebook_id
                filepath = save_section_dialog(
                    notebook_id=self._current_notebook_id,
                    section=save_section,
                    results=results,
                    notebook_name=nb_name,
                    overwrite=save_overwrite,
                )
                print(f"[Session] Dialog saved → {filepath}", flush=True)
            except Exception as e:
                print(f"[Session] Save failed: {e}", flush=True)

        return results

    # ------------------------------------------------------------------ #
    #  Internal
    # ------------------------------------------------------------------ #

    def _wait_for_answer(self) -> Optional[str]:
        """Ждёт стабильного ответа в DOM."""
        timeout = QUERY_TIMEOUT_SECONDS
        stabilization = STABILIZATION_SECONDS
        poll = POLL_INTERVAL_SECONDS
        min_checks = MIN_STABLE_CHECKS

        start = time.time()
        last_text = ""
        stable_count = 0
        stable_since = None

        # Считаем только chat-message (пары запрос+ответ), не все .message-text-content
        prev_answers_count = len(self._page.query_selector_all("chat-message"))

        print(f"  [*] Waiting for answer (prev={prev_answers_count})...", flush=True)

        while True:
            elapsed = time.time() - start
            if elapsed > timeout:
                return last_text.strip() if last_text.strip() else None

            # Загрузка?
            is_loading = False
            for sel in LOADING_SELECTORS:
                try:
                    el = self._page.query_selector(sel)
                    if el and el.is_visible():
                        is_loading = True
                        break
                except Exception:
                    pass

            if is_loading:
                stable_count = 0
                stable_since = None
                time.sleep(poll)
                continue

            # Ждём появления нового chat-message
            current_text = ""
            try:
                chat_msgs = self._page.query_selector_all("chat-message")
                if len(chat_msgs) > prev_answers_count:
                    # Новый ответ появился — берём текст из него
                    latest_msg = chat_msgs[-1]
                    for sel in RESPONSE_SELECTORS:
                        try:
                            el = latest_msg.query_selector(sel.split(" ")[-1])  # last part
                            if el:
                                text = el.inner_text()
                                if text and text.strip():
                                    current_text = text.strip()
                                    break
                        except Exception:
                            continue
                    # Fallback: inner_text всего chat-message
                    if not current_text:
                        current_text = latest_msg.inner_text().strip()
            except Exception:
                pass

            # Дополнительный fallback через обычные selectors
            if not current_text:
                for selector in RESPONSE_SELECTORS:
                    try:
                        elements = self._page.query_selector_all(selector)
                        if elements:
                            latest = elements[-1]
                            text = latest.inner_text()
                            if text and text.strip():
                                current_text = text.strip()  # Всегда берём — стабилизация сама определит
                                break
                    except Exception:
                        continue

            if current_text:
                if current_text == last_text:
                    stable_count += 1
                    if stable_since is None:
                        stable_since = time.time()
                        print(f"  [*] Stabilizing ({len(current_text)} chars)...", flush=True)
                    if stable_count >= min_checks and (time.time() - stable_since) >= stabilization:
                        print(f"  [*] Stable ({len(current_text)} chars)", flush=True)
                        return current_text
                else:
                    stable_count = 0
                    stable_since = None
                    if current_text != last_text:
                        print(f"  [*] Updated ({len(current_text)} chars)...", flush=True)
                    last_text = current_text

            time.sleep(poll)

    # ------------------------------------------------------------------ #
    #  Context manager
    # ------------------------------------------------------------------ #

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.close()


# ------------------------------------------------------------------ #
#  CLI
# ------------------------------------------------------------------ #

def main():
    import argparse, json

    parser = argparse.ArgumentParser(description="NotebookLM Session — пакетные вопросы")
    parser.add_argument("--notebook-id", "-n", required=True, help="ID ноутбука (nb-001, ...)")
    parser.add_argument("--questions", "-q", nargs="+", help="Список вопросов")
    parser.add_argument("--questions-file", help="JSON файл со списком вопросов")
    parser.add_argument("--pause", type=int, default=DEFAULT_PAUSE_SEC, help=f"Пауза между вопросами (сек, дефолт {DEFAULT_PAUSE_SEC})")
    parser.add_argument("--show-browser", action="store_true", help="Показать браузер")
    parser.add_argument("--output", "-o", help="Сохранить ответы в JSON файл")
    parser.add_argument("--section", "-s", help="Название раздела — автосохранит диалог в tender_contexts/")
    args = parser.parse_args()

    # Загружаем вопросы
    questions = []
    if args.questions_file:
        with open(args.questions_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            questions = data if isinstance(data, list) else data.get("questions", [])
    elif args.questions:
        questions = args.questions

    if not questions:
        print("[Error] Нет вопросов. Укажи --questions или --questions-file")
        return 1

    print(f"[*] Notebook: {args.notebook_id}")
    print(f"[*] Questions: {len(questions)}")
    print(f"[*] Pause: {args.pause}s")
    print()

    with NotebookLMSession(headless=not args.show_browser, pause_sec=args.pause) as session:
        if not session.open(args.notebook_id):
            print("[Error] Не удалось открыть ноутбук")
            return 1

        results = session.ask_batch(questions, pause_sec=args.pause, save_section=args.section)

    # Вывод
    print("\n" + "=" * 60)
    for i, r in enumerate(results):
        print(f"\nQ{i+1}: {r['question']}")
        print("-" * 40)
        if r["answer"]:
            print(r["answer"][:500] + ("..." if len(r["answer"]) > 500 else ""))
        else:
            print("[no answer]")
    print("=" * 60)

    # Сохранение
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n[*] Saved to {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
