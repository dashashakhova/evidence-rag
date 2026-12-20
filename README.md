# EvidenceRAG

Воспроизводимый CPU-прототип RAG с локальной базой знаний, проверяемыми цитатами, механизмом отказа и внешним источником. Разработка в рамках проектного практикума 2026. Основной интерфейс — ipywidgets в Google Colab, сервер — HTTP API. Публичный репозиторий не содержит выданных заказчиком документов, разметки, цитат и сырых отчетов. Для демонстрации приложены **вымышленные учебные данные**.

## Быстрый запуск без загрузки моделей

Python 3.10+:

```bash
python -m pip install -e . pytest
python -m pytest -q
python -m evidence_rag.release reports/source_manifest.json
python scripts/evaluate.py
python -m evidence_rag.api --data-dir examples/demo/documents --index-dir index/demo --offline
```

В другом терминале:

```bash
curl -X POST http://127.0.0.1:8000/index
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"question":"Какой срок хранения талонов?"}'
```

Ответ на синтетическом примере: 17 суток с источником DEMO-001. Вопрос о высоте Эвереста без разрешенного публичного запроса должен получить отказ. Офлайн-режим использует BM25 и экстрактивный генератор, не LLM. Локальный HTML: http://127.0.0.1:8000/.

## Основной режим (CPU, E5 + GuardedQwen)

```bash
python -m pip install -e '.[ml]'
python -m evidence_rag.api --data-dir examples/demo/documents --index-dir index/demo-ml
```

Инициализация моделей требует интернета и времени. Версии закреплены в `configs/model_revisions.json`. В Colab откройте `notebooks/Final_CPU_Widgets.ipynb`, выполните ячейки последовательно. Для проверочного режима без моделей в ячейке 2 можно определить `RUN_ML=False`. Источники и статусы выводятся прямо в форме, без публичного туннеля.

## Новый корпус / закрытый Dataset C

Укажите свою папку DOCX/TXT/MD или ZIP и новый пустой индекс (в Colab — добавьте соответствующий путь в конфигурацию `datasets` ячейки 2):

```bash
DATA_DIR=/path/to/documents INDEX_DIR=/path/to/new-index python -m evidence_rag.api --port 8000
```

Вызовите POST /index, затем GET /health. Для каталога `documents/` соседний manifest.jsonl используется при наличии. Поддерживаются source_id, имя файла, блок, точная цитата. Код, промпты, параметры, ревизии моделей не нужно менять при смене корпуса.

## Скрипт оценки и метрики

```bash
python scripts/evaluate.py --data /path/to/corpus --questions /path/to/questions.jsonl --out runs/benchmark --ml
```

Формат JSONL показан в `eval/questions.jsonl`. При `--ml` сравниваются BM25, dense и hybrid по Recall@5, MRR@5 и nDCG@5; ответы и цитаты сохраняются отдельно для проверки. Без `--ml` только BM25 + extractive. `--external` разрешает только явно указанные `public_query` в разметке. Агрегаты предыдущего эксперимента на закрытых данных: [reports/public_metrics.md](reports/public_metrics.md). Результаты не являются закрытой оценкой заказчика. Dataset C проверен по сообщению участника в Colab; официальный Dataset B еще не проверен.

## Архитектура и конфиденциальность

[Архитектура](docs/architecture.md). В API передавайте вопрос и (опционально) отдельный публичный запрос для Wikipedia: `public_query`. Не передавайте туда корпоративные сведения. Исходники моделей загружаются публично с Hugging Face на закрепленных ревизиях. Локальные документы не передаются внешнему адаптеру. API по умолчанию слушает loopback; **не выставляйте его наружу** без контроля доступа. Не публикуйте отчеты с цитатами, исходные данные, кэши или ключи.

Содержание репозитория: `src/` — ядро и API; `tests/` — автоматические тесты; `notebooks/` — основной UI; `scripts/` — оценка и диагностика; `examples/` и `eval/` — синтетические материалы; `configs/` — ревизии моделей. История публичного репозитория начинается с очищенного снимка рабочей версии, без закрытой истории разработки. Лицензия на повторное использование кода отдельно не выбрана.
