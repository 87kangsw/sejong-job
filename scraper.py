"""
채용공고 게시판 크롤러

지원 사이트:
  - 세종시설관리공단 (eGovFrame 기반)
  - 세종도시교통공사 (Bootstrap 테이블 기반)

새 사이트를 추가하려면:
  1. parse_사이트명() 함수 작성
  2. PARSERS 딕셔너리에 등록
  3. config.py의 SITES에 추가
"""

import re
import requests
from bs4 import BeautifulSoup
from dataclasses import dataclass, asdict
from typing import List, Optional
import config


@dataclass
class JobPost:
    """채용공고 하나를 나타내는 데이터 클래스"""
    post_id: str
    title: str
    date: str
    url: str
    site_name: str = ""    # 어느 사이트의 공고인지
    views: str = ""
    has_attachment: bool = False

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


# ═══════════════════════════════════════════════
#  공통 함수
# ═══════════════════════════════════════════════

def fetch_page(url: str) -> Optional[str]:
    """페이지 HTML을 가져옵니다."""
    headers = {
        "User-Agent": config.USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        "Connection": "keep-alive",
    }
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return response.text
    except requests.RequestException as e:
        print(f"[ERROR] 페이지 요청 실패: {e}")
        return None


# ═══════════════════════════════════════════════
#  파서 1: 세종시설관리공단 (sjfmc)
# ═══════════════════════════════════════════════

def parse_sjfmc(html: str, site_name: str) -> List[JobPost]:
    """eGovFrame 기반 게시판 파싱 (세종시설관리공단)"""
    soup = BeautifulSoup(html, "html.parser")
    posts = []

    # 테이블 찾기 (여러 전략)
    table = None

    # 전략 1: caption/summary에 키워드
    for t in soup.select("table"):
        caption = t.select_one("caption")
        summary = t.get("summary", "")
        caption_text = caption.get_text(strip=True) if caption else ""
        combined = caption_text + summary
        if any(kw in combined for kw in ["목록", "채용", "게시", "공고", "게시물"]):
            table = t
            break

    # 전략 2: selectBoardArticle 링크가 있는 테이블
    if not table:
        for t in soup.select("table"):
            if t.select("a[href*='selectBoardArticle']") or t.select("a[href*='nttId']"):
                table = t
                break

    # 전략 3: tbody에 행이 가장 많은 테이블
    if not table:
        best, max_rows = None, 0
        for t in soup.select("table"):
            rows = t.select("tbody tr")
            if len(rows) > max_rows:
                max_rows = len(rows)
                best = t
        if max_rows >= 2:
            table = best

    # 전략 4: 테이블이 하나뿐이면 사용
    if not table:
        tables = soup.select("table")
        if len(tables) == 1:
            table = tables[0]

    # 테이블에서 행 파싱
    if table:
        rows = table.select("tbody tr") or table.select("tr")[1:]
        for row in rows:
            cols = row.select("td")
            if len(cols) < 3:
                continue

            first_col = cols[0].get_text(strip=True)
            row_class = " ".join(row.get("class", []))
            if "공지" in first_col or "notice" in row_class.lower():
                continue

            link_tag = (
                row.select_one("a[href*='selectBoardArticle']")
                or row.select_one("a[href*='nttId']")
                or row.select_one("a[href*='javascript']")
                or row.select_one("td a")
            )
            if not link_tag:
                continue

            title = link_tag.get_text(strip=True)
            if not title:
                continue
            href = link_tag.get("href", "")

            post_id = _extract_id_sjfmc(href, first_col)
            if not post_id:
                continue

            detail_url = _build_url_sjfmc(href)
            date = _extract_date(cols)
            views = _extract_views(cols)
            has_attachment = bool(
                row.select_one("a[href*='FileDown']")
                or row.select_one("a[href*='atchFileId']")
                or row.select_one("img[alt*='첨부'], img[alt*='파일']")
            )

            posts.append(JobPost(
                post_id=post_id, title=title, date=date,
                url=detail_url, site_name=site_name,
                views=views, has_attachment=has_attachment,
            ))

    # fallback: 페이지 내 링크에서 직접 추출
    if not posts:
        links = soup.select("a[href*='selectBoardArticle']") or soup.select("a[href*='nttId']")
        seen_ids = set()
        for link in links:
            href = link.get("href", "")
            title = link.get_text(strip=True)
            if not title or len(title) < 2:
                continue
            post_id = _extract_id_sjfmc(href, "")
            if not post_id or post_id in seen_ids:
                continue
            seen_ids.add(post_id)
            parent = link.find_parent("tr") or link.find_parent("li") or link.find_parent("div")
            date = ""
            if parent:
                m = re.search(r"\d{4}[-./]\d{1,2}[-./]\d{1,2}", parent.get_text())
                if m:
                    date = m.group(0)
            posts.append(JobPost(
                post_id=post_id, title=title, date=date,
                url=_build_url_sjfmc(href), site_name=site_name,
            ))

    return posts


def _extract_id_sjfmc(href: str, fallback: str) -> str:
    match = re.search(r"nttId=(\d+)", href)
    if match:
        return match.group(1)
    match = re.search(r"['\"](\d{4,})['\"]", href)
    if match:
        return match.group(1)
    cleaned = fallback.strip()
    if cleaned.isdigit():
        return cleaned
    return ""


def _build_url_sjfmc(href: str) -> str:
    base = "https://www.sjfmc.or.kr"
    if not href:
        return ""
    if href.startswith("http"):
        return href
    if href.startswith("/"):
        return f"{base}{href}"
    if "javascript" in href.lower():
        match = re.search(r"['\"](\d+)['\"]", href)
        if match:
            return (
                f"{base}/kor/sub02_02/cop/bbs/"
                f"BBSMSTR_000000000014/selectBoardArticle.do?"
                f"nttId={match.group(1)}&bbsId=BBSMSTR_000000000014"
            )
    return f"{base}/{href}"


# ═══════════════════════════════════════════════
#  파서 2: 세종도시교통공사 (sctc)
# ═══════════════════════════════════════════════

def parse_sctc(html: str, site_name: str) -> List[JobPost]:
    """
    세종도시교통공사 게시판 파싱
    
    테이블 구조: table.table.table-bordered.table-list
    칼럼: N(번호), 분류, 제목, 작성자, 작성일, Hit
    상세 URL: /bbs/view/BBSS.../BBSW.../?category=13
    게시글 ID: BBSW... 부분
    """
    soup = BeautifulSoup(html, "html.parser")
    posts = []

    # 테이블 찾기
    table = (
        soup.select_one("table.table-list")
        or soup.select_one("table.table-bordered")
        or soup.select_one("table")
    )

    if not table:
        print(f"[WARN] [{site_name}] 테이블을 찾지 못했습니다.")
        return []

    rows = table.select("tbody tr") or table.select("tr")[1:]

    for row in rows:
        cols = row.select("td")
        if len(cols) < 4:
            continue

        # 링크 찾기 (상세 페이지)
        link_tag = row.select_one("a[href*='/bbs/view/']")
        if not link_tag:
            link_tag = row.select_one("td a")
        if not link_tag:
            continue

        title = link_tag.get_text(strip=True)
        if not title:
            continue
        href = link_tag.get("href", "")

        # 게시글 ID 추출 (BBSW... 부분)
        post_id = _extract_id_sctc(href)
        if not post_id:
            continue

        # 상세 URL
        detail_url = href if href.startswith("http") else f"https://www.sctc.kr{href}"

        # 날짜 추출
        date = _extract_date(cols)

        # 조회수 (마지막 칼럼)
        views = _extract_views(cols)

        # 분류 (두 번째 칼럼)
        category = cols[1].get_text(strip=True) if len(cols) > 1 else ""

        # 분류가 있으면 제목에 포함
        if category and category not in title:
            title = f"[{category}] {title}"

        posts.append(JobPost(
            post_id=post_id, title=title, date=date,
            url=detail_url, site_name=site_name,
            views=views,
        ))

    return posts


def _extract_id_sctc(href: str) -> str:
    """sctc.kr URL에서 게시글 ID(BBSW...) 추출"""
    match = re.search(r"(BBSW\d+)", href)
    if match:
        return match.group(1)
    # fallback: URL 경로의 마지막 부분
    parts = href.rstrip("/").split("/")
    for part in reversed(parts):
        if part and len(part) > 10 and not part.startswith("BBSS"):
            return part
    return ""


# ═══════════════════════════════════════════════
#  파서 3: 세종특별자치시 일자리센터 (sejong_jobs)
# ═══════════════════════════════════════════════

def parse_sejong_jobs(html: str, site_name: str) -> List[JobPost]:
    """
    세종특별자치시 일자리센터 채용공고 파싱

    테이블 구조: table.table-default
    칼럼: 순번, 제목, 접수기간, 등록일, 작성자, 접수상태, 조회수
    상세 URL: /prog/recruit/job/sub01_02/view.do?pageIndex=1&cntNo=...&announce_type=T1
    게시글 ID: URL의 cntNo 파라미터
    """
    soup = BeautifulSoup(html, "html.parser")
    posts = []

    table = soup.select_one("table.table-default") or soup.select_one("table")
    if not table:
        print(f"[WARN] [{site_name}] 테이블을 찾지 못했습니다.")
        return []

    rows = table.select("tbody tr") or table.select("tr")[1:]

    for row in rows:
        cols = row.select("td")
        if len(cols) < 7:
            continue

        # 공지글(td[0]에 "[공지]") 스킵
        first_col = cols[0].get_text(strip=True)
        if "공지" in first_col:
            continue

        link_tag = row.select_one("a[href*='cntNo=']") or row.select_one("td a")
        if not link_tag:
            continue

        title = link_tag.get_text(strip=True)
        if not title:
            continue
        href = link_tag.get("href", "")

        match = re.search(r"cntNo=(\d+)", href)
        if not match:
            continue
        post_id = match.group(1)

        detail_url = href if href.startswith("http") else f"https://www.sejong.go.kr{href}"

        date = cols[3].get_text(strip=True)
        status = cols[5].get_text(strip=True)
        views = cols[6].get_text(strip=True).replace(",", "")

        # 접수상태가 있으면 제목 앞에 prefix
        if status and status not in title:
            title = f"[{status}] {title}"

        posts.append(JobPost(
            post_id=post_id, title=title, date=date,
            url=detail_url, site_name=site_name,
            views=views,
        ))

    return posts


# ═══════════════════════════════════════════════
#  공통 유틸리티
# ═══════════════════════════════════════════════

def _extract_date(cols) -> str:
    """칼럼에서 날짜 추출"""
    date_pattern = re.compile(r"\d{4}[-./]\d{1,2}[-./]\d{1,2}")
    for col in cols:
        text = col.get_text(strip=True)
        match = date_pattern.search(text)
        if match:
            return match.group(0)
    return ""


def _extract_views(cols) -> str:
    """칼럼에서 조회수 추출 (뒤에서부터 순수 숫자)"""
    for col in reversed(cols):
        text = col.get_text(strip=True).replace(",", "")
        if text.isdigit() and len(text) <= 8:
            return text
    return ""


# ═══════════════════════════════════════════════
#  파서 레지스트리 & 메인 함수
# ═══════════════════════════════════════════════

PARSERS = {
    "sjfmc": parse_sjfmc,
    "sctc": parse_sctc,
    "sejong_jobs": parse_sejong_jobs,
}


def get_latest_posts_for_site(site: dict) -> List[JobPost]:
    """특정 사이트에서 최신 공고를 가져옵니다."""
    name = site["name"]
    url = site["url"]
    parser_name = site["parser"]

    parser = PARSERS.get(parser_name)
    if not parser:
        print(f"[ERROR] [{name}] 알 수 없는 파서: {parser_name}")
        return []

    print(f"[INFO] [{name}] 페이지 요청 중: {url}")
    html = fetch_page(url)
    if not html:
        return []

    posts = parser(html, name)
    print(f"[INFO] [{name}] {len(posts)}개의 게시글을 파싱했습니다.")
    return posts


def get_all_latest_posts() -> List[JobPost]:
    """모든 사이트에서 최신 공고를 가져옵니다."""
    all_posts = []
    for site in config.SITES:
        posts = get_latest_posts_for_site(site)
        all_posts.extend(posts)
    return all_posts


# ── 테스트용 ──
if __name__ == "__main__":
    for site in config.SITES:
        posts = get_latest_posts_for_site(site)
        if posts:
            print(f"\n{'='*60}")
            print(f"  {site['name']} - {len(posts)}개 게시글")
            print(f"{'='*60}\n")
            for p in posts[:5]:
                print(f"  [{p.post_id[:20]}] {p.title}")
                print(f"    날짜: {p.date}  조회: {p.views}")
                print(f"    URL: {p.url}")
                print()
        else:
            print(f"\n[{site['name']}] 파싱 실패")
