"""
알림 발송 모듈
Discord Webhook과 Telegram Bot API를 지원합니다.
"""

import requests
from typing import List
from scraper import JobPost
import config


# ═══════════════════════════════════════════════
#  Discord
# ═══════════════════════════════════════════════

def send_discord(posts: List[JobPost]):
    """Discord Webhook으로 새 공고를 알립니다. 여러 webhook이 설정되어 있으면 모두 전송합니다."""
    if not config.DISCORD_WEBHOOK_URLS:
        print("[ERROR] DISCORD_WEBHOOK_URL이 설정되지 않았습니다.")
        return

    for post in posts:
        embed = {
            "title": f"📢 {post.title}",
            "url": post.url,
            "color": 0x2B82D4,
            "fields": [],
            "footer": {"text": post.site_name or "채용공고 알림"},
        }

        if post.site_name:
            embed["fields"].append({
                "name": "🏢 기관",
                "value": post.site_name,
                "inline": True,
            })

        if post.date:
            embed["fields"].append({
                "name": "📅 등록일",
                "value": post.date,
                "inline": True,
            })

        if post.views:
            embed["fields"].append({
                "name": "👀 조회수",
                "value": post.views,
                "inline": True,
            })

        if post.has_attachment:
            embed["fields"].append({
                "name": "📎 첨부파일",
                "value": "있음",
                "inline": True,
            })

        payload = {
            "content": "🔔 **새 채용공고가 등록되었습니다!**",
            "embeds": [embed],
        }

        for idx, webhook_url in enumerate(config.DISCORD_WEBHOOK_URLS, start=1):
            label = f"#{idx}" if len(config.DISCORD_WEBHOOK_URLS) > 1 else ""
            try:
                resp = requests.post(webhook_url, json=payload, timeout=10)
                if resp.status_code == 204:
                    print(f"[OK] Discord{label} 전송 완료: [{post.site_name}] {post.title}")
                else:
                    print(f"[ERROR] Discord{label} 전송 실패 ({resp.status_code}): {resp.text}")
            except requests.RequestException as e:
                print(f"[ERROR] Discord{label} 요청 실패: {e}")


# ═══════════════════════════════════════════════
#  Telegram
# ═══════════════════════════════════════════════

def send_telegram(posts: List[JobPost]):
    """Telegram Bot API로 새 공고를 알립니다."""
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        print("[ERROR] TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 설정되지 않았습니다.")
        return

    api_url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"

    for post in posts:
        lines = [
            "🔔 <b>새 채용공고가 등록되었습니다!</b>",
            "",
            f"📢 <b>{escape_html(post.title)}</b>",
        ]

        if post.site_name:
            lines.append(f"🏢 기관: {post.site_name}")
        if post.date:
            lines.append(f"📅 등록일: {post.date}")
        if post.views:
            lines.append(f"👀 조회수: {post.views}")
        if post.has_attachment:
            lines.append("📎 첨부파일: 있음")

        lines.append("")
        lines.append(f'🔗 <a href="{post.url}">상세보기</a>')

        message = "\n".join(lines)

        payload = {
            "chat_id": config.TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }

        try:
            resp = requests.post(api_url, json=payload, timeout=10)
            result = resp.json()
            if result.get("ok"):
                print(f"[OK] Telegram 전송 완료: [{post.site_name}] {post.title}")
            else:
                print(f"[ERROR] Telegram 전송 실패: {result}")
        except requests.RequestException as e:
            print(f"[ERROR] Telegram 요청 실패: {e}")


def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ═══════════════════════════════════════════════
#  통합 발송
# ═══════════════════════════════════════════════

def send_notification(posts: List[JobPost]):
    """config에 설정된 채널로 알림 발송"""
    if not posts:
        return
    channel = config.NOTIFICATION_CHANNEL.lower()
    if channel in ("discord", "both"):
        send_discord(posts)
    if channel in ("telegram", "both"):
        send_telegram(posts)


def send_test_message():
    """알림 테스트"""
    test_post = JobPost(
        post_id="test_0000",
        title="[테스트] 알림 연결 테스트 메시지입니다",
        date="2025-01-01",
        url=config.SITES[0]["url"],
        site_name="테스트",
        views="0",
    )
    print("[INFO] 테스트 메시지를 전송합니다...")
    send_notification([test_post])
    print("[INFO] 테스트 완료. 메시지가 도착했는지 확인하세요!")


if __name__ == "__main__":
    send_test_message()
