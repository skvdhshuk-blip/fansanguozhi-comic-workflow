#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生图工具：调用兼容 Strata / OpenAI Images API 的文生图服务（Qwen-Image-2.1-Turbo）。

前置：
  1) ~/.config/strata-image.json 里有 {"base_url": "...", "api_key": "..."}（chmod 600，不进仓库）
  2) 服务在远端时自行建立 SSH 隧道/反向代理，把 base_url 指向本地端口（如 127.0.0.1:18080）

用法：
  python3 pipeline/strata_image.py --prompt-file prompt.txt --size 1088x1536 --seed 101 --out 无字页.png
  python3 pipeline/strata_image.py --prompt "..." --size 672x800 --seed 102 --out out.png
  python3 pipeline/strata_image.py --job job.json
    job.json: {"out_dir": ".", "jobs": [
        {"name": "无字页", "prompt_file": "prompt.txt", "size": "1088x1536", "seed": 101},
        {"name": "封面", "prompt": "...", "size": "1088x1536", "seed": 102}
    ]}
尺寸：宽高必须 32 的倍数（256..2048）。
"""
from __future__ import annotations

import argparse
import base64
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

CFG_PATH = pathlib.Path.home() / ".config" / "strata-image.json"


def load_cfg():
    if not CFG_PATH.exists():
        sys.exit(f"缺少 {CFG_PATH}（base_url + api_key）")
    return json.loads(CFG_PATH.read_text())


def check_size(size: str):
    w, h = [int(x) for x in size.lower().split("x")]
    for v in (w, h):
        if v < 256 or v > 2048 or v % 32 != 0:
            sys.exit(f"尺寸 {size} 不合法：宽高需为 32 的倍数，256..2048")
    return w, h


def generate(prompt: str, size: str, seed: int, out: pathlib.Path,
             background: str | None = None, timeout: int = 1800) -> dict:
    cfg = load_cfg()
    check_size(size)
    body = {"prompt": prompt, "size": size, "seed": seed, "response_format": "b64_json"}
    if background:
        body["background"] = background
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    url = cfg["base_url"].rstrip("/") + "/images/generations"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    last_err = None
    for attempt in range(1, 3):
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            detail = e.read()[:800].decode("utf-8", "replace")
            sys.exit(f"HTTP {e.code}: {detail}")
        except urllib.error.URLError as e:
            last_err = e
            print(f"  [attempt {attempt}] 连接失败: {e}. 隧道可能断了，请先运行 ensure_tunnel.sh", file=sys.stderr)
            if attempt == 2:
                sys.exit(1)
    img = base64.b64decode(data["data"][0]["b64_json"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(img)
    info = data.get("strata") or {}
    print(f"OK {out} ({len(img)} B, {round(time.time()-t0,1)}s, seed={seed}, "
          f"policy={info.get('gpu_policy')}, flatten={info.get('flatten_s')})")
    return data


def main():
    ap = argparse.ArgumentParser(description="Strata 图像服务（Qwen-Image-2.1-Turbo）生图")
    ap.add_argument("--prompt", help="提示词")
    ap.add_argument("--prompt-file", help="提示词文件")
    ap.add_argument("--size", default="1088x1536", help="WxH，32 的倍数，默认 1088x1536")
    ap.add_argument("--seed", type=int, default=0, help="随机种子（默认随机）")
    ap.add_argument("--out", help="输出 PNG 路径")
    ap.add_argument("--background", default=None, help="transparent 可跳过白底 flatten")
    ap.add_argument("--job", help="批量作业 JSON")
    a = ap.parse_args()

    if a.job:
        job = json.loads(pathlib.Path(a.job).read_text(encoding="utf-8"))
        base = pathlib.Path(a.job).resolve().parent
        out_dir = (base / job.get("out_dir", ".")).resolve()
        for j in job["jobs"]:
            if "prompt_file" in j:
                prompt = (base / j["prompt_file"]).read_text(encoding="utf-8").strip()
            else:
                prompt = j["prompt"]
            seed = j.get("seed") or int(time.time()) % 100000
            out = out_dir / (j["name"] if j["name"].endswith(".png") else j["name"] + ".png")
            generate(prompt, j.get("size", "1088x1536"), seed, out, j.get("background"))
        return

    if a.prompt_file:
        prompt = pathlib.Path(a.prompt_file).read_text(encoding="utf-8").strip()
    elif a.prompt:
        prompt = a.prompt
    else:
        sys.exit("需要 --prompt / --prompt-file / --job 之一")
    if not a.out:
        sys.exit("需要 --out")
    seed = a.seed or int(time.time()) % 100000
    generate(prompt, a.size, seed, pathlib.Path(a.out), a.background)


if __name__ == "__main__":
    main()
