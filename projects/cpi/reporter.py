# -*- coding: utf-8 -*-
"""CPIReporter - generate pricing reports in various formats.

Formats:
  - Markdown (compact, for Telegram)
  - Detailed Markdown (with component breakdown)
  - JSON (for programmatic use)
  - Summary (one-line stats)
"""

import json
from dataclasses import asdict
from typing import Union


# Color indicators
COLOR_ICONS = {
    "green": "[OK]",
    "yellow": "[~~]",
    "red": "[!!]",
    "blue": "[??]",
}

COLOR_EMOJI = {
    "green": "V",
    "yellow": "~",
    "red": "X",
    "blue": "?",
}


def _fmt_price(value: float) -> str:
    """Format price with thousands separator."""
    if value <= 0:
        return "0"
    if value >= 1_000_000:
        return f"{value:,.0f}".replace(",", " ")
    if value >= 1000:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:.0f}"


def _pct(value: float) -> str:
    """Format percentage."""
    return f"{value:.0f}%"


def _conf_color(confidence: float) -> str:
    """Return color name based on confidence."""
    if confidence >= 0.85:
        return "green"
    if confidence >= 0.60:
        return "yellow"
    return "red"


class CPIReporter:
    """Generate pricing reports."""

    def to_markdown(self, results, title: str = "VOR") -> str:
        """Compact Markdown report for Telegram.

        Args:
            results: list of PositionResult (or dicts)
            title: report title
        """
        lines = []
        lines.append(f"# {title}")
        lines.append("")

        # Summary line
        n = len(results)
        priced = sum(1 for r in results if _get(r, "total_price", 0) > 0)
        coverage = priced / n * 100 if n else 0
        confs = [_get(r, "confidence", 0) for r in results if _get(r, "confidence", 0) > 0]
        avg_conf = sum(confs) / len(confs) * 100 if confs else 0
        lines.append(
            f"Pozicij: {n} | Pokrytie: {coverage:.0f}% | Avg confidence: {avg_conf:.0f}%"
        )
        lines.append("")

        # Table header
        lines.append("| # | Pozicija | Ed. | Cena | Conf. | Cvet |")
        lines.append("|---|---------|-----|------|-------|------|")

        for i, r in enumerate(results):
            idx = _get(r, "index", i + 1)
            name = _get(r, "name", "")[:40]
            unit = _get(r, "unit", "")
            price = _fmt_price(_get(r, "total_price", 0))
            conf = _pct(_get(r, "confidence", 0) * 100)
            color = _get(r, "color", "blue")
            icon = COLOR_ICONS.get(color, "[??]")
            lines.append(f"| {idx} | {name} | {unit} | {price} | {conf} | {icon} |")

        # Grand total
        grand = sum(_get(r, "line_total", 0) for r in results)
        if grand > 0:
            lines.append("")
            lines.append(f"**Itogo: {_fmt_price(grand)} rub**")

        return "\n".join(lines)

    def to_detailed_markdown(self, results, title: str = "VOR") -> str:
        """Detailed Markdown with component breakdown.

        Args:
            results: list of PositionResult (or dicts)
            title: report title
        """
        lines = []
        lines.append(f"# {title} (detailed)")
        lines.append("")

        # Summary
        lines.append(self.summary(results))
        lines.append("")
        lines.append("---")

        for i, r in enumerate(results):
            idx = _get(r, "index", i + 1)
            name = _get(r, "name", "")
            color = _get(r, "color", "blue")
            conf = _get(r, "confidence", 0) * 100
            icon = COLOR_ICONS.get(color, "[??]")
            unit = _get(r, "unit", "")
            total = _get(r, "total_price", 0)

            lines.append("")
            lines.append(f"### #{idx}: {name} [{icon} {conf:.0f}%]")
            lines.append(f"Price: {_fmt_price(total)} rub/{unit}")

            # Component breakdown
            labour = _get(r, "labour_cost", 0)
            main_mat = _get(r, "main_material_cost", 0)
            sec_mat = _get(r, "secondary_materials_cost", 0)

            if total > 0:
                lines.append(f"  Labour: {_fmt_price(labour)} ({labour/total*100:.0f}%)")
                lines.append(f"  Main material: {_fmt_price(main_mat)} ({main_mat/total*100:.0f}%)")
                lines.append(f"  Secondary: {_fmt_price(sec_mat)} ({sec_mat/total*100:.0f}%)")

            # Materials detail
            mats = _get(r, "materials_detail", [])
            if mats:
                lines.append("  Materials:")
                for md in mats[:5]:
                    md_name = md.get("name", "")[:35] if isinstance(md, dict) else ""
                    md_cost = md.get("cost", 0) if isinstance(md, dict) else 0
                    md_src = md.get("source", "") if isinstance(md, dict) else ""
                    lines.append(f"    - {md_name}: {_fmt_price(md_cost)} [{md_src}]")

            # Validation
            hist_med = _get(r, "historical_median", 0)
            hist_range = _get(r, "historical_range", (0, 0))
            hist_n = _get(r, "historical_count", 0)
            dev = _get(r, "deviation_pct", 0)
            if hist_med > 0:
                r_lo = hist_range[0] if isinstance(hist_range, (tuple, list)) else 0
                r_hi = hist_range[1] if isinstance(hist_range, (tuple, list)) else 0
                lines.append(
                    f"  Validation: {_fmt_price(r_lo)}-{_fmt_price(r_hi)} "
                    f"(median {_fmt_price(hist_med)}, n={hist_n}, dev={dev:+.0f}%)"
                )

            # Flags
            flags = _get(r, "flags", [])
            if flags:
                lines.append(f"  Flags: {', '.join(flags)}")

            # Method
            method = _get(r, "method", "")
            lines.append(f"  Method: {method}")

        return "\n".join(lines)

    def to_json(self, results, indent: int = 2) -> str:
        """JSON export for programmatic use."""
        data = []
        for r in results:
            if isinstance(r, dict):
                data.append(r)
            elif hasattr(r, "__dict__"):
                data.append(asdict(r) if hasattr(r, "__dataclass_fields__") else r.__dict__)
            else:
                data.append(str(r))
        return json.dumps(data, ensure_ascii=False, indent=indent, default=str)

    def summary(self, results) -> str:
        """One-line summary: coverage, confidence, total."""
        n = len(results)
        priced = sum(1 for r in results if _get(r, "total_price", 0) > 0)
        coverage = priced / n * 100 if n else 0
        confs = [_get(r, "confidence", 0) for r in results if _get(r, "confidence", 0) > 0]
        avg_conf = sum(confs) / len(confs) * 100 if confs else 0
        grand = sum(_get(r, "line_total", 0) for r in results)

        # Color counts
        greens = sum(1 for r in results if _get(r, "color", "") == "green")
        yellows = sum(1 for r in results if _get(r, "color", "") == "yellow")
        reds = sum(1 for r in results if _get(r, "color", "") == "red")
        blues = sum(1 for r in results if _get(r, "color", "") == "blue")

        return (
            f"Positions: {n} | Priced: {priced} ({coverage:.0f}%) | "
            f"Avg conf: {avg_conf:.0f}% | "
            f"[OK]={greens} [~~]={yellows} [!!]={reds} [??]={blues} | "
            f"Total: {_fmt_price(grand)} rub"
        )


def _get(obj, key, default=None):
    """Get attribute from object or dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)
