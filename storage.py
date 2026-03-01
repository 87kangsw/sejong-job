"""
공고 기록 저장/관리

두 가지 모드를 지원합니다:
  - local: 로컬 JSON 파일 (로컬 실행용)
  - gist:  GitHub Gist (GitHub Actions용)
"""

import json
import os
from typing import List, Set

import requests as req

import config
from scraper import JobPost


# ═══════════════════════════════════════════════
#  로컬 파일 저장소
# ═══════════════════════════════════════════════

def _load_local() -> Set[str]:
    if not os.path.exists(config.DATA_FILE):
        return set()
    try:
        with open(config.DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(data.get("seen_ids", []))
    except (json.JSONDecodeError, KeyError):
        return set()


def _save_local(seen_ids: Set[str]):
    with open(config.DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({"seen_ids": sorted(list(seen_ids))}, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════
#  GitHub Gist 저장소
# ═══════════════════════════════════════════════

def _gist_headers():
    return {
        "Authorization": f"token {config.GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
    }


def _load_gist() -> Set[str]:
    if not config.GIST_ID or not config.GH_TOKEN:
        print("[ERROR] GIST_ID 또는 GH_TOKEN이 설정되지 않았습니다.")
        return set()

    try:
        resp = req.get(
            f"https://api.github.com/gists/{config.GIST_ID}",
            headers=_gist_headers(),
            timeout=15,
        )
        resp.raise_for_status()
        gist = resp.json()

        content = gist["files"].get(config.GIST_FILENAME, {}).get("content", "{}")
        data = json.loads(content)
        seen_ids = set(data.get("seen_ids", []))
        print(f"[INFO] Gist에서 {len(seen_ids)}개의 기록을 불러왔습니다.")
        return seen_ids

    except Exception as e:
        print(f"[ERROR] Gist 읽기 실패: {e}")
        return set()


def _save_gist(seen_ids: Set[str]):
    if not config.GIST_ID or not config.GH_TOKEN:
        print("[ERROR] GIST_ID 또는 GH_TOKEN이 설정되지 않았습니다.")
        return

    content = json.dumps(
        {"seen_ids": sorted(list(seen_ids))},
        ensure_ascii=False,
        indent=2,
    )

    try:
        resp = req.patch(
            f"https://api.github.com/gists/{config.GIST_ID}",
            headers=_gist_headers(),
            json={
                "files": {
                    config.GIST_FILENAME: {"content": content}
                }
            },
            timeout=15,
        )
        resp.raise_for_status()
        print(f"[OK] Gist에 {len(seen_ids)}개의 기록을 저장했습니다.")

    except Exception as e:
        print(f"[ERROR] Gist 쓰기 실패: {e}")


# ═══════════════════════════════════════════════
#  통합 인터페이스
# ═══════════════════════════════════════════════

def load_seen_ids() -> Set[str]:
    if config.STORAGE_MODE == "gist":
        return _load_gist()
    return _load_local()


def save_seen_ids(seen_ids: Set[str]):
    if config.STORAGE_MODE == "gist":
        _save_gist(seen_ids)
    else:
        _save_local(seen_ids)


def filter_new_posts(posts: List[JobPost]) -> List[JobPost]:
    """새로운 공고만 필터링합니다."""
    seen_ids = load_seen_ids()

    # 첫 실행: 저장만 하고 알림 없음
    if not seen_ids:
        print("[INFO] 첫 실행입니다. 현재 공고 목록을 저장합니다. (알림 없음)")
        all_ids = {p.post_id for p in posts if p.post_id}
        save_seen_ids(all_ids)
        return []

    new_posts = [p for p in posts if p.post_id and p.post_id not in seen_ids]

    if new_posts:
        updated_ids = seen_ids | {p.post_id for p in new_posts}
        save_seen_ids(updated_ids)
        print(f"[INFO] 새 공고 {len(new_posts)}건 발견!")
    else:
        print("[INFO] 새 공고가 없습니다.")

    return new_posts


def reset_storage():
    """저장 초기화"""
    if config.STORAGE_MODE == "gist":
        _save_gist(set())
        print("[INFO] Gist를 초기화했습니다.")
    else:
        if os.path.exists(config.DATA_FILE):
            os.remove(config.DATA_FILE)
            print("[INFO] 저장 파일을 초기화했습니다.")


def get_stats() -> dict:
    seen_ids = load_seen_ids()
    return {
        "total_seen": len(seen_ids),
        "storage_mode": config.STORAGE_MODE,
        "file_exists": bool(seen_ids),
    }
