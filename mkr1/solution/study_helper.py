"""Локальний AI-конспектувач лекцій та методичок (МКР №1).

Перетворює .html, .md або .txt файли на структурований Markdown-конспект:
- стислі ключові тези;
- чеклист практичних завдань / вимог;
- флеш-картки для повторення (Питання :: Відповідь).

Працює через локальний OpenAI-сумісний API (Ollama) без хмарних витрат.
"""

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path
from openai import OpenAI, APIConnectionError, APITimeoutError

SYSTEM_PROMPT = (
    "Ти — академічний асистент студента-програміста. На основі наданого навчального тексту "
    "створи структурований конспект українською мовою у форматі Markdown з трьох секцій:\n"
    "1. ## Ключові тези (5–7 коротких маркованих пунктів)\n"
    "2. ## Чеклист завдань і вимог (що конкретно потрібно зробити/знати)\n"
    "3. ## Флеш-картки для повторення (рівно 5 рядків у форматі: `Питання :: Відповідь`)\n\n"
    "Не вигадуй фактів, яких немає у тексті. Відповідай стисло і по суті."
)


def extract_clean_text(file_path: Path, max_chars: int = 3500) -> str:
    """Читає .html/.md/.txt файл і прибирає HTML/CSS/JS розмітку."""
    raw = file_path.read_text(encoding="utf-8", errors="ignore")
    if file_path.suffix.lower() in {".html", ".htm"}:
        raw = re.sub(r"<style.*?</style>|<script.*?</script>", " ", raw, flags=re.S | re.I)
        raw = re.sub(r"</?(p|div|h[1-6]|li|tr|br|pre|code)[^>]*>", "\n", raw, flags=re.I)
        raw = re.sub(r"<[^>]+>", " ", raw)
    lines = [re.sub(r"\s+", " ", line).strip() for line in raw.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned[:max_chars]


def append_log(log_path: Path, record: dict) -> None:
    """Дописує запис про запуск у JSONL-лог для доказової бази."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def process_file(
    client: OpenAI,
    input_path: Path,
    output_dir: Path,
    model: str,
    log_path: Path,
) -> Path:
    text = extract_clean_text(input_path)
    if not text:
        raise ValueError(f"Файл {input_path} порожній після очищення.")

    t0 = time.perf_counter()
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        frequency_penalty=0.4,
        max_tokens=700,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Назва файлу: {input_path.name}\n\nТекст:\n{text}"},
        ],
    )
    elapsed = round(time.perf_counter() - t0, 2)
    result_md = (response.choices[0].message.content or "").strip()
    if not result_md:
        raise RuntimeError("Модель повернула порожню відповідь.")

    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"{input_path.stem}_summary.md"
    header = (
        f"# Конспект: {input_path.name}\n\n"
        f"- **Модель:** `{model}`\n"
        f"- **Час обробки:** `{elapsed} с`\n"
        f"- **Оброблено символів:** `{len(text)}`\n\n---\n\n"
    )
    out_file.write_text(header + result_md + "\n", encoding="utf-8")

    append_log(
        log_path,
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "input_file": input_path.name,
            "output_file": out_file.name,
            "chars_in": len(text),
            "chars_out": len(result_md),
            "elapsed_s": elapsed,
            "model": model,
            "status": "ok",
        },
    )
    print(f"[OK] {input_path.name} -> {out_file.name} ({elapsed} с)")
    return out_file


def main():
    parser = argparse.ArgumentParser(description="Локальний AI-конспектувач методичок і нотаток")
    parser.add_argument("--input", required=True, help="Шлях до файлу (.html/.md/.txt) або папки з файлами")
    parser.add_argument("--output", default="./summaries", help="Папка для збереження конспектів")
    parser.add_argument("--model", default="qwen2.5:1.5b", help="Назва моделі в Ollama")
    parser.add_argument("--base-url", default="http://localhost:11434/v1", help="OpenAI-сумісний URL Ollama")
    parser.add_argument("--log-file", default="../evidence/run_history.jsonl", help="Файл журналу запусків")
    args = parser.parse_args()

    in_path = Path(args.input)
    out_dir = Path(args.output)
    log_path = Path(args.log_file)

    if not in_path.exists():
        raise FileNotFoundError(f"Не знайдено шлях: {in_path}")

    files = (
        [p for p in sorted(in_path.iterdir()) if p.suffix.lower() in {".html", ".htm", ".md", ".txt"}]
        if in_path.is_dir()
        else [in_path]
    )
    if not files:
        raise ValueError("Не знайдено жодного .html/.md/.txt файлу для обробки.")

    client = OpenAI(base_url=args.base_url, api_key="ollama", timeout=120.0)

    try:
        for file_item in files:
            process_file(client, file_item, out_dir, args.model, log_path)
    except APIConnectionError:
        print("[ПОМИЛКА] Сервер Ollama недоступний. Запустіть `ollama serve` перед використанням.")
        raise SystemExit(1)
    except APITimeoutError:
        print("[ПОМИЛКА] Перевищено таймаут очікування відповіді від моделі.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
