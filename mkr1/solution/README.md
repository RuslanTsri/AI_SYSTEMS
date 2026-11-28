# Локальний AI-конспектувач лекцій та методичок

CLI-утиліта, яка очищає `.html`/`.md`/`.txt` матеріали від розмітки та генерує структурований Markdown-конспект (ключові тези, чеклист завдань і 5 флеш-карток) через локальну модель **Ollama** (`qwen2.5:1.5b`).

## Вимоги та встановлення
1. Встановлена **Ollama** (<https://ollama.com/download>) та завантажена модель:
   ```powershell
   ollama pull qwen2.5:1.5b
   ```
2. Python 3.10+ та `uv` (або пакет `openai`).

## Запуск
1. Переконайтеся, що запущено локальний сервер Ollama (`ollama serve`).
2. Запустіть обробку одного файлу або цілої папки:
   ```powershell
   cd mkr1
   uv run --with openai python solution/study_helper.py --input "../Методички/СШІ_ЛР4/Локальний запуск і оптимізація моделей.html" --output "./evidence/summaries" --log-file "./evidence/run_history.jsonl"
   ```
3. Готові конспекти з'являться в `--output`, а статистика запусків — у `evidence/run_history.jsonl`.
