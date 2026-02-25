# Архитектура системы расценки тендеров
## ЖК Муза (Мангазея) — Sonnet+Opus Agent System

---

## 1. ОБЗОР СИСТЕМЫ — Компоненты и связи

```mermaid
graph TB
    subgraph EXTERNAL["🌐 Внешние источники данных"]
        GS[("📊 Google Sheets\nВОР заказчика\n12KPn73...")]
        NB[("🤖 NotebookLM\nnb-004 ЖК Муза\nnb-008 ЖК Муза 2")]
        OAI[("🔑 OpenAI API\ntext-embedding-3-small\nДля поиска цен")]
    end

    subgraph BROWSER["🌐 Clawd Browser (постоянный)"]
        CDP["CDP endpoint\nlocalhost:18800\nPID ~285116"]
        NB_TAB["📑 Вкладка NotebookLM\nАвторизован через\nbrowser_profile"]
    end

    subgraph AVR["💰 База цен АВР"]
        CALC_DB[("📁 calc_db.json\n3225 позиций\nс реальными ценами")]
        CALC_EMBS[("📁 calc_db_embs.npz\n3225 векторов\n1536 измерений")]
    end

    subgraph VALIDATOR["🔧 vor_validator (Python)"]
        VP["vor_parser.py\nЧтение ВОР\nиз Google Sheets"]
        AVR_M["avr_matcher.py\nПоиск цен через\nCosine Similarity"]
        PR["price_resolver.py\nИерархия источников:\n1. AVR база\n2. NotebookLM\n3. Ручной ввод"]
        VAL["validator.py\nКлассификация\n🟢🟡🔴"]
        REP["report_generator.py\nMarkdown + Sheets"]
    end

    subgraph NB_SKILL["📚 NotebookLM Skill"]
        NB_SES["notebooklm_session.py\nПостоянная сессия\n(браузер не закрывается)"]
        SAVE_D["save_dialog.py\nСохранение диалога\nв tender_contexts/"]
        ASK_Q["ask_question.py\nОдиночный вопрос\n(fallback)"]
    end

    subgraph AGENTS["🤖 Агентная система"]
        COORD["👑 Coordinator\nClaude Sonnet 4.6\nОркестратор"]
        SON["🔧 Sonnet-Agent\nClaude Sonnet 4.6\nСкилл: kladka-expert\nИсполнитель"]
        OPU["🧠 Opus-Agent\nClaude Opus 4.6\nСкилл: tender-qa-opus\nАналитик/QA"]
    end

    subgraph FILES["📁 Файлы тендера"]
        VOR_RAW["01_vor_raw.json\nИсходный ВОР"]
        VOR_ENR["02_vor_enriched.json\nВОР + NB контекст"]
        CTX["03_context_kladka.md\nДиалог с NotebookLM"]
        PRICE["04_pricing_results.json\nРезультаты расценки"]
        QUEST["05_questions.md\nВопросы заказчику"]
        REPORT["06_report.md\nФинальный отчёт"]
        WLOG["WORK_LOG.md\nЖурнал работы агентов"]
        CKPT["checkpoints/\nСжатые контексты"]
    end

    GS -->|"MCP mcporter\nЧитаем ВОР"| VP
    VP --> VOR_RAW
    OAI -->|"Embeddings запрос"| AVR_M
    CALC_DB --> PR
    CALC_EMBS --> AVR_M
    AVR_M --> PR
    PR --> VAL

    NB -->|"Вопросы/Ответы"| NB_TAB
    NB_TAB -->|"Через CDP"| NB_SES
    NB_SES --> SAVE_D
    SAVE_D --> CTX
    CDP --> NB_TAB

    VOR_RAW --> SON
    CTX --> SON
    SON -->|"top-5 кандидатов"| OPU
    OPU -->|"✅ цена выбрана"| PRICE
    PRICE --> REP
    REP --> REPORT
    REP -->|"Обновить лист"| GS

    COORD --> SON
    COORD --> OPU
    SON -->|"Лог шага"| WLOG
    OPU -->|"Лог решения"| WLOG
    WLOG --> CKPT
```

---

## 2. ПОТОК ДАННЫХ — Один раздел (Кладка)

```mermaid
flowchart LR
    A[/"📊 Google Sheets\nВОР заказчика"/] -->|"1. Читать все строки"| B["Парсинг ВОР\nvor_parser.py"]
    B -->|"2. Семантический фильтр\n'кладка|кирпич|газобетон|блоки'"| C["Позиции Кладки\n01_vor_raw.json"]
    
    C -->|"3. Для каждой позиции\nнайти в контексте NB"| D["Обогащение ВОР\nматериал, бренд,\nтребования"]
    
    E[/"🤖 NotebookLM\nnb-004 Муза"/] -->|"10+ вопросов\nпо кладке"| F["Контекст раздела\n03_context_kladka.md"]
    F --> D
    
    D -->|"4. Обогащённый ВОР"| G["02_vor_enriched.json"]
    
    G -->|"5. Каждая позиция"| H["AVR поиск\ntext-embedding-3-small\ntop-10 кандидатов"]
    
    H -->|"6. top-5 кандидатов"| I["🧠 Opus выбирает цену\nВЫШЕ СРЕДНЕЙ\nиз верхней трети"]
    
    I -->|"🟢 confidence ≥ 0.65"| J["Цена найдена"]
    I -->|"🟡 confidence 0.45-0.65"| K["Требует уточнения"]
    I -->|"🔴 не найдено"| L["Вопрос заказчику\n05_questions.md"]
    
    J --> M["04_pricing_results.json"]
    K --> M
    
    M --> N["📊 Google Sheets\nлист Кладка_результат\nс цветами 🟢🟡🔴"]
    M --> O["06_report.md\nФинальный отчёт"]
    O -->|"Сводка"| P[/"💬 Telegram\nГосподину"/]
```

---

## 3. ВЗАИМОДЕЙСТВИЕ АГЕНТОВ — Sonnet + Opus

```mermaid
sequenceDiagram
    participant G as 👤 Господин
    participant C as 👑 Coordinator<br/>(Sonnet 4.6)
    participant S as 🔧 Sonnet-Agent<br/>(kladka-expert)
    participant O as 🧠 Opus-Agent<br/>(tender-qa-opus)
    participant F as 📁 Файлы<br/>тендера

    G->>C: "Расценить Кладку ЖК Муза"
    C->>S: spawn + скилл kladka-expert
    C->>O: spawn + скилл tender-qa-opus

    loop Этапы 0-6
        C->>S: "Выполни этап N"
        S->>F: Читает данные
        S->>S: Делает работу медленно
        S->>F: WORK_LOG.md — записывает шаг
        S->>C: "Этап N выполнен, результат: [файл]"
        
        C->>O: "Проверь этап N: [данные]"
        O->>O: Применяет чеклист
        
        alt ✅ Одобрено
            O->>F: WORK_LOG.md — записывает решение
            O->>C: "✅ OK, можно продолжать"
            C->>S: "Переходи к этапу N+1"
        else ❌ Правки
            O->>F: WORK_LOG.md — записывает замечания
            O->>C: "❌ ПРАВКИ: [конкретно что]"
            C->>S: "Исправь: [замечания]"
            S->>F: Исправляет
            S->>C: "Исправлено"
            C->>O: "Перепроверь"
        end
        
        Note over S,O: После этапа — компрессия контекста
        S->>F: checkpoint_N.md
        O->>F: checkpoint_N.md (дополняет)
        Note over S: Контекст сжат
    end

    C->>G: "📊 Кладка расценена\nСумма: X руб\n🟢: N / 🟡: M / 🔴: K"
    G->>C: "✅ Переходим к Монолиту" или "❌ Правки"
```

---

## 4. СТРУКТУРА ФАЙЛОВ — Что и где хранится

```mermaid
graph TD
    ROOT["📁 C:/Users/kuklev.d.s/clawd/"]
    
    ROOT --> SKILLS["📁 skills/"]
    ROOT --> TENDER["📁 tender_muza/"]
    ROOT --> NB_SKILL2["📁 skills/notebooklm/"]
    ROOT --> MEM["📁 memory/"]

    SKILLS --> TP["📁 tender-pricing/\n🗂 SKILL.md — мастер-архитектура\n🗂 MASTER_PLAN.md — полный план"]
    SKILLS --> KE["📁 kladka-expert/\n🗂 SKILL.md — для Sonnet\nЭкспертиза по кладке"]
    SKILLS --> TQO["📁 tender-qa-opus/\n🗂 SKILL.md — для Opus\nQA чеклисты"]

    TENDER --> KLADKA["📁 kladka/"]
    KLADKA --> F1["📄 01_vor_raw.json\nВОР заказчика (исходник)"]
    KLADKA --> F2["📄 02_vor_enriched.json\nВОР + данные из NB"]
    KLADKA --> F3["📄 03_context_kladka.md\nДиалог с NotebookLM"]
    KLADKA --> F4["📄 04_pricing_results.json\nРезультаты расценки"]
    KLADKA --> F5["📄 05_questions.md\nВопросы заказчику"]
    KLADKA --> F6["📄 06_report.md\nФинальный отчёт"]
    KLADKA --> WLOG2["📄 WORK_LOG.md\nЖурнал Sonnet + Opus"]
    KLADKA --> CKPTS["📁 checkpoints/\nСжатые контексты этапов"]
    KLADKA --> REVIEWS["📁 opus_reviews/\nОтзывы Opus по шагам"]

    NB_SKILL2 --> DATA["📁 data/"]
    DATA --> TC["📁 tender_contexts/"]
    TC --> NB004["📁 nb-004/\nМуза"]
    NB004 --> KMD["📄 Кладка.md\nКэш диалога NB"]
    NB004 --> MMD["📄 Монолит.md\n(создать позже)"]
    DATA --> BST["📁 browser_state/\nКуки авторизации NB"]

    MEM --> CS["📄 company_specifics.md\nСпецифика тендерного отдела"]
    MEM --> MEMMD["📄 MEMORY.md\nДолгосрочная память"]
```

---

## 5. МОДЕЛЬ ДАННЫХ — Позиция ВОР и её расценка

```mermaid
erDiagram
    VOR_POSITION {
        string num "Номер позиции (1.1, 1.2...)"
        string name "Наименование работы"
        string unit "Единица (м3, м2, шт)"
        float volume "Объём из ВОР заказчика"
        string section "Раздел (Кладка, Монолит...)"
        int row_original "Строка в Google Sheets"
    }

    NB_CONTEXT {
        string question "Вопрос к NotebookLM"
        string answer "Ответ NotebookLM"
        string material "Материал из документации"
        string brand "Бренд из документации"
        string requirements "Особые требования"
        float volume_doc "Объём из документации"
    }

    AVR_CANDIDATE {
        string avr_name "Название в базе АВР"
        float avr_price "Цена (руб/ед)"
        string avr_unit "Единица АВР"
        float similarity "Cosine similarity"
        float confidence "Итоговый score"
        string source_object "Объект-источник"
        string subcontractor "Подрядчик"
    }

    PRICING_RESULT {
        string num "Номер позиции"
        float selected_price "Выбранная цена"
        string price_source "Источник цены"
        float confidence "Уверенность"
        string opus_reasoning "Обоснование Opus"
        string status "green|yellow|red"
        float total_sum "volume * price"
        string questions "Вопросы заказчику"
    }

    OPUS_REVIEW {
        string step "Этап проверки"
        string decision "OK / ПРАВКИ"
        string checklist "Пройденные пункты"
        string issues "Замечания"
        string recommendations "Рекомендации"
        string timestamp "Время проверки"
    }

    VOR_POSITION ||--o{ NB_CONTEXT : "обогащается"
    VOR_POSITION ||--|{ AVR_CANDIDATE : "ищет кандидатов"
    AVR_CANDIDATE ||--|| PRICING_RESULT : "лучший выбирается"
    NB_CONTEXT ||--o| PRICING_RESULT : "даёт контекст"
    PRICING_RESULT ||--o{ OPUS_REVIEW : "проверяется"
```

---

## 6. СОСТОЯНИЯ ПОЗИЦИИ ВОР

```mermaid
stateDiagram-v2
    [*] --> Новая: Прочитана из ВОР

    Новая --> Обогащённая: NotebookLM дал контекст
    Новая --> Обогащённая: Контекст не найден (пусто)

    Обогащённая --> ПоискАВР: Sonnet ищет в базе

    ПоискАВР --> НайденКандидат: top-10 найдено
    ПоискАВР --> НетКандидата: AVR пустой

    НайденКандидат --> OpusАнализ: top-5 → Opus
    НетКандидата --> ВопросNB: Sonnet спрашивает NB

    ВопросNB --> НайденаЦена: NB дал цену
    ВопросNB --> Красный: NB не знает

    OpusАнализ --> Зелёный: confidence ≥ 0.65 ✅
    OpusАнализ --> Жёлтый: confidence 0.45-0.65 ⚠️
    OpusАнализ --> Красный: не подходит ❌
    НайденаЦена --> Зелёный: принята

    Зелёный --> Отчёт: Расценена 🟢
    Жёлтый --> Отчёт: Расценена условно 🟡
    Красный --> ВопросыЗаказчику: Вопрос сформирован 🔴
    ВопросыЗаказчику --> [*]
    Отчёт --> [*]
```

---

## 7. ТЕХНОЛОГИЧЕСКИЙ СТЕК

```mermaid
graph LR
    subgraph AI["🤖 AI Модели"]
        S46["Claude Sonnet 4.6\nИсполнитель + Coordinator"]
        O46["Claude Opus 4.6\nАналитик/QA"]
        OAI2["OpenAI\ntext-embedding-3-small\nПоиск цен в AVR"]
    end

    subgraph INFRA["🔧 Инфраструктура"]
        CLAWD["Clawdbot Gateway\nОркестрация агентов"]
        CDP2["Chrome CDP :18800\nПостоянный браузер"]
        MCP["mcporter MCP\n4 сервера подключено"]
    end

    subgraph DATA2["📊 Данные"]
        GS2["Google Sheets\nВОР заказчика"]
        NB2["NotebookLM\n13 блокнотов тендеров"]
        AVR2["АВР база\n3225 позиций с ценами"]
    end

    subgraph CODE["💻 Python код"]
        PW["patchright\nPlaywright anti-detect"]
        NP["numpy\nCosine similarity"]
        PY["Python 3.14\nОсновной язык"]
    end

    S46 --> CLAWD
    O46 --> CLAWD
    CLAWD --> MCP
    MCP --> GS2
    PW --> CDP2
    CDP2 --> NB2
    OAI2 --> AVR2
    NP --> AVR2
```

---

*Диаграмма описывает систему расценки тендеров, разработанную 2026-02-18*
*Рендерится в: GitHub, Obsidian, Notion, mermaid.live*
