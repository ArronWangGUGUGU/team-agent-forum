#!/bin/bash
set -eu
cd "$(dirname "$0")"
if ! curl --noproxy '*' -fsS -o /dev/null http://127.0.0.1:8742/; then
    echo '主控台尚未运行，请先在项目目录执行 ./install-admin.sh'
    exit 1
fi
pbcopy < data/admin.token
echo '管理令牌已复制，请在本机主控台粘贴登录。登录后请清空剪贴板。'
open http://127.0.0.1:8742/
