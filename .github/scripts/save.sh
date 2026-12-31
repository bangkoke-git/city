#!/usr/bin/env bash
# 바뀐 자료를 main에 저장: save.sh <기록 글> <파일이나 폴더 …>
# 다른 자동 갱신이나 게시가 같은 때 저장하면 거절되므로 쉬었다가 다시
git add -A -- "${@:2}"
git diff --cached --quiet && exit 0
python3 "$(dirname "$0")/feed.py" || true   # 새로 생긴 것을 새 소식(okjeong/feed.txt)에 한 줄씩. 틀려도 저장은 그대로 함
git config user.name 'github-actions[bot]'
git config user.email '41898700+github-actions[bot]@users.noreply.github.com'
git commit -m "$1" || exit 1
for rest in 5 15 40 90 0; do
  git pull --rebase origin main && git push && exit 0
  git rebase --abort 2>/dev/null
  sleep "$rest"
done
exit 1
