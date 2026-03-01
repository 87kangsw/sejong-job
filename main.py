"""
채용공고 알림 봇 - 메인 실행 파일

사용법:
  python3 main.py              # 봇 실행 (주기적 체크)
  python3 main.py --once       # 한 번만 체크하고 종료
  python3 main.py --test       # 알림 테스트 메시지 발송
  python3 main.py --reset      # 저장 데이터 초기화
  python3 main.py --debug      # 크롤링 결과만 출력 (알림 없음)
"""

import sys
import time
import signal
from datetime import datetime

import config
from scraper import get_all_latest_posts, get_latest_posts_for_site
from storage import filter_new_posts, reset_storage, get_stats
from notifier import send_notification, send_test_message


def check_once():
    """한 번 체크: 크롤링 → 새 공고 감지 → 알림 발송"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n{'='*50}")
    print(f"[{now}] 채용공고 확인 중...")
    print(f"{'='*50}")

    # 1. 모든 사이트 크롤링
    posts = get_all_latest_posts()
    if not posts:
        print("[WARN] 게시글을 가져오지 못했습니다. 다음 주기에 재시도합니다.")
        return

    # 2. 새 공고 필터링
    new_posts = filter_new_posts(posts)

    # 3. 알림 발송
    if new_posts:
        print(f"\n🔔 새 공고 {len(new_posts)}건:")
        for p in new_posts:
            print(f"  → [{p.site_name}] {p.title} ({p.date})")
        send_notification(new_posts)
    else:
        print("새 공고가 없습니다. ✓")


def run_scheduler():
    """주기적으로 체크를 반복합니다."""
    interval = config.CHECK_INTERVAL
    minutes = interval // 60

    print("╔══════════════════════════════════════════════════╗")
    print("║      채용공고 알림 봇 시작!                     ║")
    print("╠══════════════════════════════════════════════════╣")
    for site in config.SITES:
        name = site["name"]
        print(f"║  📌 {name:<42} ║")
    print(f"║  🔔 알림: {config.NOTIFICATION_CHANNEL.upper():<37} ║")
    print(f"║  ⏰ 주기: {minutes}분 간격{' ' * (34 - len(str(minutes)))}║")
    print("╚══════════════════════════════════════════════════╝")

    stats = get_stats()
    if stats["file_exists"]:
        print(f"[INFO] 이전 기록: {stats['total_seen']}개 공고 저장됨")
    else:
        print("[INFO] 첫 실행입니다. 현재 공고를 저장한 뒤 모니터링을 시작합니다.")

    print("\n종료하려면 Ctrl+C를 누르세요.\n")

    def handle_exit(sig, frame):
        print("\n\n[INFO] 봇을 종료합니다. 👋")
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    check_once()

    while True:
        next_check = datetime.now().strftime("%H:%M")
        print(f"\n⏰ 다음 체크: {minutes}분 후 (현재 {next_check})")
        time.sleep(interval)
        check_once()


def debug_mode():
    """디버그: 크롤링 결과를 사이트별로 출력"""
    print("[DEBUG] 크롤링 결과 확인 모드\n")

    total = 0
    for site in config.SITES:
        posts = get_latest_posts_for_site(site)
        total += len(posts)

        print(f"\n{'='*60}")
        print(f"  {site['name']}  ({len(posts)}개)")
        print(f"{'='*60}")

        if not posts:
            print("  ❌ 게시글을 파싱하지 못했습니다.")
            continue

        for i, p in enumerate(posts, 1):
            print(f"  {i:>3}. {p.title}")
            print(f"       ID: {p.post_id[:30]}  날짜: {p.date}  조회: {p.views}")
            print(f"       URL: {p.url}")
            print()

    print(f"\n전체: {total}개 게시글")


def main():
    args = sys.argv[1:]

    if "--test" in args:
        send_test_message()
    elif "--once" in args:
        check_once()
    elif "--reset" in args:
        reset_storage()
    elif "--debug" in args:
        debug_mode()
    else:
        run_scheduler()


if __name__ == "__main__":
    main()
