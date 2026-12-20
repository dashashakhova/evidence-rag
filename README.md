# EvidenceRAG

RAG-система с локальной базой знаний и внешним источником. Кейс 4, проектный практикум 2026.

## Архитектура
- Python 3.10+, CPU; BM25 и multilingual-e5-small, гибридный поиск (RRF).
- Qwen2.5-0.5B-Instruct (GuardedQwen) выбирает подтверждающую цитату. При недостатке доказательств система отказывается от ответа.
- Wikipedia API — отдельный публичный запрос; локальные документы не передаются внешнему источнику.
- HTTP API, интерфейс ipywidgets в Google Colab, локальный веб-интерфейс.

Ревизии моделей закреплены в `configs/model_revisions.json`. [Архитектура](docs/architecture.md).

## Запуск

**Colab:** [Final_CPU_Widgets.ipynb](https://colab.research.google.com/github/dashashakhova/evidence-rag/blob/main/notebooks/Final_CPU_Widgets.ipynb). Ячейки 1–4: подготовка, индексация, контрольные запросы и интерфейс. A и C доступны из репозитория; для B предусмотрена отдельная ячейка загрузки (при наличии архива). `RUN_ML=False` — резервный экстрактивный режим без моделей.

**Локально:**

```bash
python -m pip install -e '.[ml]'
python -m evidence_rag.api --data-dir datasets/Dataset_C.zip --index-dir index/c --port 8000
```

```bash
curl -X POST http://127.0.0.1:8000/index
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"question":"Сколько человек допускается в зале «Маяк»?"}'
```

UI: http://127.0.0.1:8000/. Для смены корпуса — `--data-dir` (ZIP или каталог DOCX/TXT/MD) и новый `--index-dir`. Опция `--offline` запускает BM25 + ExtractiveGenerator. Параметры поиска и модели при смене корпуса не меняются.

## Результаты

Dataset A: 88 документов, 1462 чанка, 0 ошибок. Предварительная test-выборка (10 размеченных вопросов, @5):

| Метод | Recall | MRR | nDCG |
|---|---:|---:|---:|
| BM25 | 1.000 | 0.850 | 0.889 |
| Dense | 1.000 | 1.000 | 1.000 |
| Hybrid | 1.000 | 0.950 | 0.963 |

Hybrid выбран по dev-выборке. Ответы GuardedQwen: 14/16 локальных, 4/4 корректных отказа, 2/2 внешних ответа (один частичный). 14/14 локальных цитат подтверждены по исходным документам. Строгая ручная оценка команды — 19/22; выборка небольшая, оценка не независимая.

Dataset C: 8 документов, 8 чанков, 0 ошибок; 9/9 технических сценариев в офлайн-проверке и, по результату контрольного запуска участника, в Colab с GuardedQwen. Dataset B не предоставлен, результаты на нем не заявляем.

Подробные результаты и разбор ошибок: [отчет](docs/acceptance.md), [проверка Dataset C](docs/dataset_c_ui_acceptance.md), исходные отчеты в `reports/`.

## Воспроизводимость

```bash
python -m pip install -e . pytest
python -m pytest -q
python -m evidence_rag.release reports/source_manifest.json
python scripts/evaluate.py --data datasets/Dataset_A.zip --questions eval/questions.jsonl --out runs/benchmark --ml --external
```

Без `--ml` — baseline BM25. `--external` разрешает только явные публичные запросы из разметки.

`src/` — ядро и API; `configs/` — параметры и ревизии; `datasets/` — исходные учебные архивы и SHA-256; `eval/` — разметка; `tests/` — тесты; `notebooks/` — Colab; `reports/` — результаты экспериментов; `scripts/` — оценка и диагностика. Закрытый B, индексы, кеши и ключи в репозиторий не входят.
