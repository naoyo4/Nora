#!/bin/sh
# 日記とページを GitHub に送る。公開中なら、1、2分でページに反映される。
cd "$(dirname "$0")" || exit 1
git add -A
git diff --cached --quiet && { echo "変わった所がないので、何も送りません。"; exit 0; }
git commit -q -m "日記 $(date '+%Y-%m-%d %H:%M')" && git push -q && echo "送りました。"
