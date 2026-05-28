"""
설정 파일

로컬 실행: 아래 값을 직접 수정
GitHub Actions: Secrets에서 환경변수로 주입
"""

import os

# ──────────────────────────────────────────────
# 크롤링 대상 사이트 목록
# ──────────────────────────────────────────────
SITES = [
    {
        "name": "세종시설관리공단",
        "url": (
            "https://www.sjfmc.or.kr/kor/sub02_02/cop/bbs/"
            "BBSMSTR_000000000014/selectBoardList.do"
        ),
        "parser": "sjfmc",
    },
    {
        "name": "세종도시교통공사",
        "url": "https://www.sctc.kr/bbs/BBSS1612050907003021/?category=13",
        "parser": "sctc",
    },
    {
        "name": "세종시 일자리센터",
        "url": "https://www.sejong.go.kr/prog/recruit/job/sub01_02/T1/list.do",
        "parser": "sejong_jobs",
    },
]

# ──────────────────────────────────────────────
# 크롤링 주기 (로컬 실행 시, 초 단위)
# ──────────────────────────────────────────────
CHECK_INTERVAL = 30 * 60

# ──────────────────────────────────────────────
# 알림 채널 설정
# 환경변수가 있으면 환경변수 사용, 없으면 아래 기본값 사용
# ──────────────────────────────────────────────
NOTIFICATION_CHANNEL = os.environ.get("NOTIFICATION_CHANNEL", "discord")

DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")
DISCORD_WEBHOOK_URL_2 = os.environ.get("DISCORD_WEBHOOK_URL_2", "")

DISCORD_WEBHOOK_URLS = [u for u in (DISCORD_WEBHOOK_URL, DISCORD_WEBHOOK_URL_2) if u]

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# ──────────────────────────────────────────────
# 저장소 설정
# "local": 로컬 JSON 파일 사용
# "gist":  GitHub Gist 사용 (GitHub Actions용)
# ──────────────────────────────────────────────
STORAGE_MODE = os.environ.get("STORAGE_MODE", "local")

# Gist 설정 (STORAGE_MODE가 "gist"일 때 사용)
GIST_ID = os.environ.get("GIST_ID", "")
GH_TOKEN = os.environ.get("GH_TOKEN", "")
GIST_FILENAME = "seen_posts.json"

# ──────────────────────────────────────────────
# 기타 설정
# ──────────────────────────────────────────────
DATA_FILE = "seen_posts.json"

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
