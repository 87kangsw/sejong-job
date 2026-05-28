# 📢 채용공고 알림 봇

지자체 채용정보 게시판을 주기적으로 확인하여, 새 공고가 올라오면 Discord 또는 Telegram으로 알려주는 봇입니다.

GitHub Actions로 30분마다 자동 실행되며, 공고 기록은 GitHub Gist에 저장됩니다.

## 모니터링 대상

| 기관 | 페이지 |
|------|--------|
| 세종시설관리공단 | [채용정보](https://www.sjfmc.or.kr/kor/sub02_02/cop/bbs/BBSMSTR_000000000014/selectBoardList.do) |
| 세종도시교통공사 | [채용정보(공고)](https://www.sctc.kr/bbs/BBSS1612050907003021/?category=13) |

## 🚀 GitHub Actions로 실행하기

### 1. 사전 준비

아래 3가지를 미리 만들어두세요.

**Discord Webhook URL**
> 디스코드 서버 → 채널 편집(⚙️) → 연동 → 웹후크 → 새 웹후크 → URL 복사

**GitHub Gist**
> https://gist.github.com → Secret Gist 생성
> 파일명: `seen_posts.json` / 내용: `{}`
> 생성 후 URL에서 Gist ID 복사 (`https://gist.github.com/유저명/여기가_GIST_ID`)

**GitHub Personal Access Token**
> https://github.com/settings/tokens → Generate new token (classic)
> Scope: **`gist`** 에만 체크 → 토큰 복사

### 2. Secrets 등록

레포의 **Settings → Secrets and variables → Actions → New repository secret**에서:

| Secret 이름 | 값 |
|---|---|
| `DISCORD_WEBHOOK_URL` | 디스코드 웹훅 URL |
| `DISCORD_WEBHOOK_URL_2` | (선택) 두 번째 디스코드 웹훅 URL |
| `GIST_ID` | Gist ID |
| `GH_TOKEN` | Personal Access Token |

> 💡 `DISCORD_WEBHOOK_URL_2`까지 설정하면 두 채널 모두에 동일한 알림이 전송됩니다.

### 3. 레포에 코드 푸시

```bash
git clone https://github.com/본인유저명/레포이름.git
cd 레포이름

# 이 프로젝트 파일들을 복사한 뒤
git add .
git commit -m "채용공고 알림 봇"
git push
```

### 4. 첫 실행

레포의 **Actions** 탭 → **채용공고 체크** → **Run workflow** 버튼 클릭

첫 실행 시에는 현재 공고 목록을 Gist에 저장만 하고 알림은 보내지 않습니다.
이후부터 30분마다 자동으로 실행되며, 새 공고가 올라오면 디스코드로 알림이 옵니다.

## 🖥️ 로컬에서 실행하기 (선택)

GitHub Actions 대신 직접 실행할 수도 있습니다.

```bash
cd job_alert

# 가상환경 생성 및 활성화
python3 -m venv venv
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt

# config.py에서 DISCORD_WEBHOOK_URL 직접 입력 후:
python main.py --debug    # 크롤링 테스트
python main.py --test     # 알림 테스트
python main.py            # 봇 시작 (30분 간격)
```

> ⚠️ 로컬 실행 시에는 `STORAGE_MODE`가 기본값 `local`이므로 Gist 대신 `seen_posts.json` 파일을 사용합니다.
> 터미널을 새로 열었다면 `source venv/bin/activate`를 다시 실행하세요.

## 📖 명령어 모음

| 명령어 | 설명 |
|--------|------|
| `python main.py` | 봇 실행 (주기적 모니터링) |
| `python main.py --once` | 한 번만 체크하고 종료 (GitHub Actions용) |
| `python main.py --test` | 테스트 알림 메시지 발송 |
| `python main.py --debug` | 크롤링 결과만 확인 (알림 없음) |
| `python main.py --reset` | 저장 데이터 초기화 |

## 🔧 커스터마이징

### 체크 주기 변경

`.github/workflows/job_check.yml`에서 cron 표현식을 수정하세요:

```yaml
schedule:
  - cron: '*/30 * * * *'   # 30분마다 (기본)
  - cron: '0 * * * *'      # 1시간마다
  - cron: '0 9,18 * * *'   # 매일 오전 9시, 오후 6시 (UTC 기준)
```

> 💡 GitHub Actions cron은 UTC 기준입니다. KST = UTC + 9시간

### 모니터링 사이트 추가

`config.py`의 `SITES` 리스트에 항목을 추가하고, `scraper.py`에 파서를 작성하면 됩니다.

### 특정 키워드만 알림 받기

`storage.py`의 `filter_new_posts()`에서 키워드 필터 추가:

```python
new_posts = [p for p in new_posts if "정규직" in p.title or "채용" in p.title]
```

## 📁 프로젝트 구조

```
job_alert/
├── .github/workflows/
│   └── job_check.yml     # GitHub Actions 워크플로우
├── main.py               # 메인 실행 파일
├── config.py             # 설정 (환경변수 → Secrets 연동)
├── scraper.py            # 웹 크롤러 (사이트별 파서)
├── notifier.py           # 알림 발송 (Discord / Telegram)
├── storage.py            # 공고 기록 관리 (로컬 파일 / Gist)
├── requirements.txt      # Python 패키지 목록
├── .gitignore
└── README.md
```

## ❓ FAQ

**Q: 첫 실행 시 알림이 안 와요**
A: 정상입니다! 첫 실행 시에는 현재 공고를 저장만 합니다. 이후 새 공고가 올라오면 알림이 옵니다.

**Q: Actions가 실행은 되는데 알림이 안 와요**
A: Actions 로그를 확인하세요. Secrets 이름이 정확한지 (`DISCORD_WEBHOOK_URL`, `GIST_ID`, `GH_TOKEN`), 값에 앞뒤 공백이 없는지 체크하세요.

**Q: 크롤링이 갑자기 안 돼요**
A: 사이트 구조가 변경되었을 수 있습니다. 로컬에서 `python main.py --debug`로 확인 후 `scraper.py` 파서를 수정하세요.

**Q: Discord와 Telegram 둘 다 알림 받고 싶어요**
A: Secrets에 `NOTIFICATION_CHANNEL` = `both`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`를 추가하세요.
