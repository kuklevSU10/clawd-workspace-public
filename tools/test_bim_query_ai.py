# -*- coding: utf-8 -*-
"""Test AI interpretation layer in bim_query.

Usage:
    python tools/test_bim_query_ai.py                  # live AI calls
    OPENAI_API_KEY=invalid python tools/test_bim_query_ai.py  # test fallback
"""
import asyncio
import json
import os
import sys

# ---------------------------------------------------------------------------
# Inline copy of _ai_interpret_query (standalone, no MCP deps needed)
# ---------------------------------------------------------------------------

_AI_CACHE: dict = {}


async def _ai_interpret_query(query: str) -> dict:
    """Standalone copy for testing (same logic as bim_query.py)."""
    cache_key = query.strip().lower()
    if cache_key in _AI_CACHE:
        print(f"  [CACHE HIT] {query!r}")
        return _AI_CACHE[cache_key]

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        return None

    try:
        import openai
        client = openai.AsyncOpenAI(api_key=api_key)

        system_msg = (
            "You are a BIM assistant. Extract structured info from queries about "
            "building elements. Categories (use exact name): Walls/Floors/Roofs/"
            "Doors/Windows/Stairs/Ramps/Ceilings/StructuralColumns/StructuralFraming/"
            "StructuralFoundation/Pipes/Ducts/CableTray/Furniture/"
            "MechanicalEquipment/LightingFixtures/ElectricalEquipment/Rooms. "
            "Respond ONLY with valid JSON matching the schema."
        )

        schema = {
            "type": "object",
            "properties": {
                "category":     {"type": "string"},
                "level_filter": {"type": "string"},
                "keywords":     {"type": "array", "items": {"type": "string"}},
                "intent":       {"type": "string", "enum": ["list", "count", "volume", "filter"]},
                "confidence":   {"type": "number"},
            },
            "required": ["category", "level_filter", "keywords", "intent", "confidence"],
            "additionalProperties": False,
        }

        resp = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user",   "content": "Query: " + query},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "bim_query_interpretation",
                    "strict": True,
                    "schema": schema,
                },
            },
            temperature=0,
            max_tokens=256,
        )
        result = json.loads(resp.choices[0].message.content)
        _AI_CACHE[cache_key] = result
        return result
    except Exception as exc:
        print(f"  [AI ERROR] {exc}")
        return None


# ---------------------------------------------------------------------------
# Keyword fallback (mirrors bim_query._extract_category_from_query)
# ---------------------------------------------------------------------------

def _keyword_fallback(query_lower: str) -> str:
    mappings = [
        (['\u0441\u0442\u0435\u043d', 'wall', '\u043a\u043b\u0430\u0434\u043a', '\u043a\u0438\u0440\u043f\u0438\u0447'], 'Walls'),
        (['\u043f\u0435\u0440\u0435\u043a\u0440\u044b\u0442\u0438', '\u043f\u043b\u0438\u0442', 'floor', 'slab'], 'Floors'),
        (['\u043a\u0440\u043e\u0432\u043b', 'roof'], 'Roofs'),
        (['\u043f\u043e\u0442\u043e\u043b\u043e\u043a', 'ceiling'], 'Ceilings'),
        (['\u043a\u043e\u043b\u043e\u043d\u043d', 'column'], 'StructuralColumns'),
        (['\u0431\u0430\u043b\u043a', 'beam', '\u0440\u0438\u0433\u0435\u043b', 'framing', '\u043f\u0435\u0440\u0435\u043c\u044b\u0447\u043a'], 'StructuralFraming'),
        (['\u0444\u0443\u043d\u0434\u0430\u043c\u0435\u043d\u0442', 'foundation'], 'StructuralFoundation'),
        (['\u0434\u0432\u0435\u0440', 'door'], 'Doors'),
        (['\u043e\u043a\u043d', 'window'], 'Windows'),
        (['\u043b\u0435\u0441\u0442\u043d\u0438\u0446', 'stair'], 'Stairs'),
        (['\u0442\u0440\u0443\u0431', 'pipe'], 'Pipes'),
        (['\u0432\u043e\u0437\u0434\u0443\u0445\u043e\u0432\u043e\u0434', 'duct'], 'Ducts'),
    ]
    for keywords, category in mappings:
        for kw in keywords:
            if kw in query_lower:
                return category
    return 'Walls'


# ---------------------------------------------------------------------------
# Test queries
# ---------------------------------------------------------------------------

QUERIES = [
    ('\u0441\u043a\u043e\u043b\u044c\u043a\u043e \u043a\u0438\u0440\u043f\u0438\u0447\u0430 \u043d\u0430 \u0442\u0440\u0435\u0442\u044c\u0435\u043c \u044d\u0442\u0430\u0436\u0435',    'Walls + level 3'),
    ('\u043f\u043e\u043a\u0430\u0436\u0438 \u0432\u0441\u0435 \u043f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0438 \u0432\u044b\u0448\u0435 2\u043c',   'StructuralFraming + height filter'),
    ('\u043a\u0430\u043a\u043e\u0439 \u043e\u0431\u044a\u0451\u043c \u0431\u0435\u0442\u043e\u043d\u0430 \u0432 \u0444\u0443\u043d\u0434\u0430\u043c\u0435\u043d\u0442\u0435',   'StructuralFoundation (volume intent)'),
    ('doors on level 5',   'Doors + level filter (English)'),
    ('walls thicker than 400mm',   'Walls + width filter (English)'),
]


async def main():
    api_key = os.environ.get('OPENAI_API_KEY', '')
    print('=' * 65)
    print('BIM Query AI Interpretation Test')
    print('OPENAI_API_KEY present: {}'.format(bool(api_key)))
    if api_key and api_key.startswith('sk-'):
        print('Key looks valid (starts with sk-)')
    elif api_key:
        print('Key value: {}...  (may be invalid - fallback will be tested)'.format(api_key[:8]))
    else:
        print('No key - all results will use keyword fallback')
    print('=' * 65)

    for query, expected_hint in QUERIES:
        print('\nQuery : {!r}'.format(query))
        print('Expect: {}'.format(expected_hint))

        ai_result = await _ai_interpret_query(query)
        if ai_result:
            print('AI    : category={:<30s}  level={!r:<6s}  intent={!r:<8s}  conf={:.2f}'.format(
                repr(ai_result['category']),
                ai_result['level_filter'],
                ai_result['intent'],
                ai_result['confidence'],
            ))
            print('       keywords={}'.format(ai_result['keywords']))
        else:
            fallback_cat = _keyword_fallback(query.lower())
            print('FALLBACK (keyword): category={!r}'.format(fallback_cat))

    # Cache hit test
    print('\n--- Cache test (repeat first query) ---')
    await _ai_interpret_query(QUERIES[0][0])  # should print [CACHE HIT] if API worked

    print('\nDone.')


if __name__ == '__main__':
    asyncio.run(main())
