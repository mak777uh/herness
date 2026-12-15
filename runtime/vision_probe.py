#!/usr/bin/env python3
"""Vision-фоллбэк для herness-ui (E-004): анализ картинки прямой пробой Alibaba.

Ключ читается из --key-file (C:\\111\\env\\secrets\\bailian_key.txt), не печатается.
Результат — одна JSON-строка: {"ok": true, "model": "...", "text": "...", "usage": {...}}
или {"ok": false, "error": "..."} (exit 1).
"""
import argparse
import base64
import json
import mimetypes
import sys
import urllib.request

ENDPOINT = "https://token-plan.maas.qwencloudapi.com/compatible-mode/v1/chat/completions"
MAX_BYTES = 8 * 1024 * 1024


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--prompt", default="")
    ap.add_argument("--model", default="deepseek-v4.1-flash-1214")
    ap.add_argument("--key-file", required=True)
    args = ap.parse_args()
    try:
        with open(args.key_file, encoding="utf-8") as fh:
            key = fh.read().strip()
        if not key:
            raise RuntimeError("пустой файл ключа")
        with open(args.image, "rb") as fh:
            data = fh.read()
        if len(data) > MAX_BYTES:
            raise RuntimeError("картинка больше 8 МБ")
        mime = mimetypes.guess_type(args.image)[0] or "image/png"
        url = "data:%s;base64,%s" % (mime, base64.b64encode(data).decode("ascii"))
        content = []
        if args.prompt.strip():
            content.append({"type": "text", "text": args.prompt.strip()})
        content.append({"type": "image_url", "image_url": {"url": url}})
        body = json.dumps({
            "model": args.model,
            "messages": [
                {"role": "system", "content": "Ты анализируешь изображение для агента herness. Ответь кратко и по делу по-русски."},
                {"role": "user", "content": content},
            ],
            "max_tokens": 700,
        }).encode("utf-8")
        req = urllib.request.Request(ENDPOINT, data=body, method="POST")
        req.add_header("Authorization", "Bearer " + key)
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", "herness-ui-vision/1.0")
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                status = int(resp.status)
                raw = resp.read()
        except urllib.error.HTTPError as err:
            status = int(err.code)
            raw = err.read() or b""
        parsed = json.loads(raw.decode("utf-8", "replace")) if raw else {}
        msg = ((parsed.get("choices") or [{}])[0].get("message") or {})
        text = (msg.get("content") or "").strip()
        if not text:
            text = (msg.get("reasoning_content") or "").strip()
        if status != 200:
            err = parsed.get("error") if isinstance(parsed, dict) else None
            raise RuntimeError("HTTP %s: %s" % (status, err or raw[:200].decode("utf-8", "replace")))
        if not text:
            raise RuntimeError("пустой ответ модели")
        print(json.dumps({
            "ok": True,
            "status": status,
            "model": parsed.get("model") or args.model,
            "text": text,
            "usage": parsed.get("usage"),
        }, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
