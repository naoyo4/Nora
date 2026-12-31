#!/usr/bin/env python3
"""野良AIに、ひとこと見せて、独り言を日記に書かせる道具。

使い方:  python3 ~/Nora/nora.py            （聞かれたら、ひとこと書いて Enter）
         python3 ~/Nora/nora.py "ひとこと"
         python3 ~/Nora/nora.py 写真.jpg "ひとこと"   （写真を1枚見せる。jpg か png）

写真は読むだけで、日記にもこのフォルダーにも写さない。

つなぐ先は、このPCの中の Ollama だけ。
"""
import base64
import datetime
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    import readline                        # 矢印・BackSpace・Delete で直せるようにする
except ImportError:
    readline = None

MODEL = "g26"                              # ollama list に出る名前
URL = "http://127.0.0.1:11434/api/chat"
HERE = Path(__file__).resolve().parent
SEIKAKU = HERE / "soul.txt"
NIKKI = HERE / "diary.md"
YOMU = 5000                                # 読み返す日記の長さ（文字）。長いほど遅い
YOUBI = "月火水木金土日"
SHASHIN = (".jpg", ".jpeg", ".png")
DAME = (".heic", ".heif", ".webp", ".gif", ".avif")   # 読めるか分からない形


def yomikaesu():
    """日記を新しいほうから YOMU 文字ぶん、日付の切れ目で返す。"""
    text = NIKKI.read_text(encoding="utf-8")
    parts = ["## " + p.strip() for p in text.split("\n## ")[1:]]
    kept, total = [], 0
    for p in reversed(parts):
        if kept and total + len(p) > YOMU:
            break
        kept.append(p)
        total += len(p)
    return "\n\n".join(reversed(kept))


def kiku(system, user, think=True, shashin=None):
    hanashi = {"role": "user", "content": user}
    if shashin:
        hanashi["images"] = [shashin]
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     hanashi],
        "stream": True,
        "options": {"num_ctx": 8192, "num_predict": 800},
    }
    if think:
        body["think"] = False              # 長考させない
    req = urllib.request.Request(
        URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    out = []
    try:
        with opener.open(req, timeout=1800) as r:
            for line in r:
                d = json.loads(line)
                if d.get("error"):
                    sys.exit("\nOllama のエラー: " + d["error"])
                s = d.get("message", {}).get("content", "")
                print(s, end="", flush=True)
                out.append(s)
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        if think and "think" in msg:       # think の指定に対応しないモデル
            return kiku(system, user, think=False, shashin=shashin)
        sys.exit(f"Ollama のエラー: {msg}")
    except urllib.error.URLError:
        sys.exit("Ollama につながりません。起動しているか確かめてください。")
    print()
    return "".join(out).strip()


def kaku():
    """ひとことを書いてもらう。変な文字（制御文字）が混ざったら、伝えずに書き直し。"""
    while True:
        s = input("今日のひとこと: ").strip()
        if all(c.isprintable() or c in "\n\t\u3000" for c in s):
            return s
        print("変な文字が混ざっていたので、まだ伝えていません。もう一度書いてください。")


def miseru(args):
    """最初の言葉が写真のファイル名なら、写真と残りの言葉に分ける。"""
    if not args or not args[0].lower().endswith(SHASHIN + DAME):
        return None, args
    f = Path(args[0]).expanduser()
    if f.suffix.lower() in DAME:
        sys.exit("この形の写真は見せられません。jpg か png にしてください。まだ伝えていません。")
    if not f.is_file():
        sys.exit(f"写真が見つかりません: {f}\nまだ伝えていません。")
    return base64.b64encode(f.read_bytes()).decode(), args[1:]


def main():
    shashin, args = miseru(sys.argv[1:])
    hitokoto = " ".join(args).strip() or kaku()
    if not hitokoto:
        sys.exit("何も書かれていないので、起こさずに終わります。")
    now = datetime.datetime.now()
    hi = f"{now:%Y-%m-%d}（{YOUBI[now.weekday()]}）{now:%H:%M}"
    system = SEIKAKU.read_text(encoding="utf-8")
    user = (f"これまでの日記:\n\n{yomikaesu()}\n\n---\n\n"
            f"いまは {hi}。野良人が、{'写真を1枚見せて、' if shashin else ''}こう言いました。\n「{hitokoto}」\n\n"
            "今日の独り言を書いてください。本文だけを書き、日付や題は付けないでください。")
    if shashin:                            # 日記は先に読ませ、写真を最後のひとことの隣に置く
        nikki, _, ato = user.rpartition("\n\n---\n\n")
        system += "\n\n---\n\n" + nikki
        user = ato + ("\nまず、いま見せた写真に何が写っているかをよく見て、それについて書いてください。"
                      "日記にある前の写真の話を、くり返さないでください。")
    print("起きています……（最初は時間がかかります）\n", flush=True)
    kotae = kiku(system, user, shashin=shashin)
    if not kotae:
        sys.exit("何も言いませんでした。日記には書いていません。")
    with NIKKI.open("a", encoding="utf-8") as f:
        f.write(f"\n## {hi}\n\n野良人：{'（写真を1枚見せて）' if shashin else ''}{hitokoto}\n\n{kotae}\n")
    print("\n（日記に書きました）")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n（やめました。日記には書いていません）")
