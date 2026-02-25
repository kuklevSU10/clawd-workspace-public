"""
Answer Extractor for NotebookLM

DOM-based answer extraction with time-based stability detection.
Replaces unreliable clipboard-based copying with direct DOM text extraction.
"""

import time
import logging
from typing import Optional, List

logger = logging.getLogger(__name__)


class AnswerExtractor:
    """
    Extract answer text from NotebookLM page with stability detection.
    
    Features:
    - Time-based stability detection (text unchanged for N seconds)
    - Multiple fallback selectors
    - Thinking/loading state detection
    - Retry logic for transient failures
    """
    
    # Selectors for finding response text (in priority order)
    DEFAULT_RESPONSE_SELECTORS = [
        ".to-user-container .message-text-content",  # Primary - chat response
        "[data-message-author='bot'] .message-text-content",
        "[data-message-author='assistant'] .message-text-content",
        ".response-container .message-content",
        ".chat-response .text-content",
        "[role='article'] .message-text-content",  # Accessibility fallback
    ]
    
    # Selectors for detecting "thinking" state
    THINKING_SELECTORS = [
        "div.thinking-message",
        ".loading-indicator",
        "[data-loading='true']",
        ".generating-response",
    ]
    
    def __init__(
        self,
        page,
        selectors: Optional[List[str]] = None,
        timeout_seconds: float = 180.0,
        stability_seconds: float = 2.0,
        check_interval: float = 0.5,
        max_retries: int = 3,
    ):
        """
        Initialize the extractor.
        
        Args:
            page: Playwright page object
            selectors: List of CSS selectors to try (in order)
            timeout_seconds: Max time to wait for response
            stability_seconds: How long text must be stable to consider complete
            check_interval: Time between stability checks
            max_retries: Number of retries on failure
        """
        self.page = page
        self.selectors = selectors or self.DEFAULT_RESPONSE_SELECTORS
        self.timeout_seconds = timeout_seconds
        self.stability_seconds = stability_seconds
        self.check_interval = check_interval
        self.max_retries = max_retries
    
    def wait_for_response(self) -> Optional[str]:
        """
        Wait for a stable response from NotebookLM.
        
        Returns:
            The response text, or None if timeout/failure
        """
        for attempt in range(1, self.max_retries + 1):
            logger.info(f"Attempt {attempt}/{self.max_retries} to extract response")
            
            result = self._wait_for_stable_text()
            if result:
                return result
            
            if attempt < self.max_retries:
                logger.warning(f"Attempt {attempt} failed, retrying...")
                time.sleep(1.0)
        
        logger.error("All extraction attempts failed")
        return None
    
    def _wait_for_stable_text(self) -> Optional[str]:
        """
        Core polling loop with time-based stability detection.
        """
        deadline = time.time() + self.timeout_seconds
        last_text: Optional[str] = None
        stable_since: Optional[float] = None
        
        while time.time() < deadline:
            # Check if still thinking
            if self._is_thinking():
                logger.debug("NotebookLM is still thinking...")
                stable_since = None  # Reset stability
                time.sleep(self.check_interval)
                continue
            
            # Try to get response text
            current_text = self._get_response_text()
            
            if not current_text:
                # No text found yet
                stable_since = None
                time.sleep(self.check_interval)
                continue
            
            # Check stability
            if current_text == last_text:
                # Text unchanged - track stability time
                if stable_since is None:
                    stable_since = time.time()
                    logger.debug(f"Text stable, starting timer...")
                
                elapsed = time.time() - stable_since
                logger.debug(f"Stability: {elapsed:.1f}s / {self.stability_seconds}s")
                
                if elapsed >= self.stability_seconds:
                    logger.info(f"Response stabilized after {elapsed:.1f}s")
                    return current_text
            else:
                # Text changed - reset stability timer
                logger.debug(f"Text changed: {current_text[:50]}...")
                stable_since = None
                last_text = current_text
            
            time.sleep(self.check_interval)
        
        logger.warning(f"Timeout after {self.timeout_seconds}s")
        # Return whatever we have, even if not fully stable
        return last_text
    
    def _is_thinking(self) -> bool:
        """Check if NotebookLM is still generating a response."""
        for selector in self.THINKING_SELECTORS:
            try:
                element = self.page.query_selector(selector)
                if element and element.is_visible():
                    return True
            except Exception:
                continue
        return False
    
    def _get_response_text(self) -> Optional[str]:
        """
        Extract response text using fallback selectors.
        
        Returns the text from the LAST (newest) matching element.
        """
        for selector in self.selectors:
            try:
                elements = self.page.query_selector_all(selector)
                if not elements:
                    continue
                
                # Get the last (newest) response
                latest = elements[-1]
                text = latest.inner_text()
                
                if text:
                    text = text.strip()
                    
                    # Filter out loading states
                    if self._is_loading_text(text):
                        continue
                    
                    if text:
                        return text
            
            except Exception as e:
                logger.debug(f"Selector {selector} failed: {e}")
                continue
        
        return None
    
    def _is_loading_text(self, text: str) -> bool:
        """Check if text is a loading/placeholder message."""
        loading_patterns = [
            "thinking",
            "loading",
            "generating",
            "please wait",
            "...",
        ]
        
        text_lower = text.lower()
        
        # Short text that looks like loading
        if len(text) < 30:
            for pattern in loading_patterns:
                if pattern in text_lower:
                    return True
        
        return False


def split_for_telegram(text: str, max_length: int = 4096) -> List[str]:
    """
    Split text into chunks suitable for Telegram messages.
    
    Splits at paragraph boundaries when possible, otherwise at sentence
    boundaries, otherwise at word boundaries.
    
    Args:
        text: Text to split
        max_length: Maximum length per chunk (Telegram limit is 4096)
    
    Returns:
        List of text chunks
    """
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    remaining = text
    
    while len(remaining) > max_length:
        # Find a good break point
        chunk = remaining[:max_length]
        
        # Try to break at paragraph
        para_break = chunk.rfind("\n\n")
        if para_break > max_length // 2:
            chunk = remaining[:para_break]
            remaining = remaining[para_break + 2:]
            chunks.append(chunk.strip())
            continue
        
        # Try to break at newline
        line_break = chunk.rfind("\n")
        if line_break > max_length // 2:
            chunk = remaining[:line_break]
            remaining = remaining[line_break + 1:]
            chunks.append(chunk.strip())
            continue
        
        # Try to break at sentence
        for punct in [". ", "! ", "? "]:
            sent_break = chunk.rfind(punct)
            if sent_break > max_length // 2:
                chunk = remaining[:sent_break + 1]
                remaining = remaining[sent_break + 2:]
                chunks.append(chunk.strip())
                break
        else:
            # Break at word boundary
            space_break = chunk.rfind(" ")
            if space_break > max_length // 2:
                chunk = remaining[:space_break]
                remaining = remaining[space_break + 1:]
            else:
                # Hard break
                chunk = remaining[:max_length]
                remaining = remaining[max_length:]
            
            chunks.append(chunk.strip())
    
    if remaining.strip():
        chunks.append(remaining.strip())
    
    return chunks
