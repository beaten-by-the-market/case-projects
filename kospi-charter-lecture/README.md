# kospi-charter 강의

[kospi-charter](https://github.com/beaten-by-the-market/case-projects/tree/kospi-charter/kospi-charter)(코스피 상장회사 정관의 결산배당 기준일 판별) 강의 자료입니다.
코딩을 모르는 분을 대상으로, 단계마다 **무엇이 받아지고, 어디에 생기고, 어떻게 생겼는지**를 보여 줍니다.

* **1부: 올해 어떻게 했나.** 코스피 14사의 받은 것을 지우고, 기준일 2026-11-16 으로 처음부터 다시 받아 같은 판정이 나오는지 봅니다.
* **2부: 내년에 새 인수자는 어떻게 하나.** 기준일만 2026-12-12 로 옮겨 다시 돌리면, 새로 나온 공시만 받고 나머지는 이어받는 모습을 봅니다.

## 바로 보기

웹에서 바로 보기: https://beaten-by-the-market.github.io/case-projects/kospi-charter-lecture/lecture/단계별보기.html
(같은 파일 [`lecture/단계별보기.html`](lecture/단계별보기.html)을 내려받아 크롬으로 열어도 됩니다.) 1부 · 2부 단계마다 받은 파일의 실제 내용(공시 목록 응답 · 정관 글 · 쪽 그림 · 표 · 대비표)과 업무 흐름 도식이 페이지 안에 들어 있어, 인터넷이 없어도 그대로 보입니다. 단계마다 있는 '열기' 링크는 각자 PC 의 `work/` 사본을 가리켜, 웹에서는 열리지 않습니다.
강의 진행 안내는 [`lecture/강의안내.md`](lecture/강의안내.md)에 있습니다.

## 처음 쓰는 분 (코딩도 Claude 도 처음일 때)

**보기만 할 때**는 위 '바로 보기' 주소를 크롬으로 열면 됩니다. 설치할 것이 없습니다.

**직접 돌려 볼 때**도 명령어는 직접 치지 않습니다. 아래 '다른 PC 에서 준비하기'는 Claude 가 읽고 하는 차례이고, 사람은 Claude 가 못 하는 것만 합니다.

**본인이 하는 것**

| 무엇 | 어떻게 |
|---|---|
| Claude 데스크톱 앱 | https://claude.ai/download 에서 받아 설치하고, 유료 Claude 계정(Pro · Max 또는 회사 계정)으로 로그인합니다. **직접 설치하는 프로그램은 이것 하나**입니다. Git · Python 은 Claude 가 설치합니다 |
| DART 인증키 | [OpenDART](https://opendart.fss.or.kr) 회원가입 → '인증키 신청'. 본인 명의로, 강의 전날 미리 받아 둡니다 |
| 인수인계 zip | 강사에게 받아 PC 에 둡니다(약 2GB, 풀지 않습니다) |
| 빈 폴더 | 예: 바탕화면에 `강의` 폴더를 만듭니다. 디스크는 약 8GB 가 필요합니다 |
| 키 넣기 | Claude 가 `.env` 파일을 메모장으로 열어 주면 `DART_API_KEY=` 뒤에 키를 붙여 넣고 저장합니다. **키는 대화창에 붙여 넣지 않습니다** |
| 허용 · 설치 창 | Claude 가 명령을 돌려도 되는지 물으면 읽어 보고 허용합니다. Git 을 설치할 때 Windows 가 '이 앱이 디바이스를 변경하도록 허용하시겠어요?'라고 물으면 '예' |

**Claude 에게 하는 말** — 앱의 Code 탭에서 빈 폴더를 고른 뒤

1. 준비:
   > https://github.com/beaten-by-the-market/case-projects/tree/kospi-charter/kospi-charter-lecture 의 README 에 있는 '다른 PC 에서 준비하기'대로 이 폴더에 준비해 줘. Git · Python 이 없으면 먼저 설치해 줘. 인수인계 zip 은 (zip 위치)에 있어. 키는 내가 .env 에 직접 넣을게.
2. 1부: "1부 돌려 줘". 서브에이전트 차례에서 멈추면 "멈춘 단계의 지시.md 대로 서브에이전트로 해 줘".
3. 2부: "2부 돌려 줘". 멈추면 1부와 같이.

**알아 둘 것**

* 사용 한도에 걸리면 기다렸다가 "이어서 해 줘"라고 합니다. 하던 자리에서 이어 갑니다.
* 회사 PC 에서 프로그램 설치가 막혀 있으면, 전산 담당에게 Git for Windows 와 Python 3.11 이상 설치를 부탁합니다.
* 걸리는 시간: 준비는 프로그램 설치를 빼고 약 3~4분, 1부는 서브에이전트까지 약 10분, 2부는 약 5분입니다(아래 '걸리는 시간'). 여기에 Claude 와 주고받는 시간이 더해집니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `lecture/` | 강의 안내 · 단계별 보기(html)와 그것을 만드는 스크립트 · 시연 세트 14사(`lecture_set.csv`) · 세트 지우기(`reset_set.py`) · 결과 확인(`check_set.py`) · 웹에서 여는 대시보드 사본(`site_reset/` 세트를 뺀 것 · `site_part1/` 1부 결과 · `site_part2/` 2부 결과, 만드는 스크립트 `make_site_copy.py`) |
| `part1/` · `part2/` | 단계를 묶은 실행 스크립트. 서브에이전트(Claude) 차례에서 멈춘다 — `a` → 서브에이전트 → `b` → 서브에이전트 → `c` |
| `run_logs/part1` · `part2` | 예행 때의 실행 기록 |
| `seed/2026-11-16/` | 기준일 11/16 에 받아 둔 OpenDART 공시 목록 응답 · KIND 상장회사 목록(7MB, 공개 데이터). 원본은 깃허브에 넣지 않는 캐시라, 이것이 없으면 다른 PC 에서 1부 목록이 원본과 달라진다(아래 3) |
| `work/` | 강의 사본 두 개(`part1/kospi-charter` · `part2/kospi-charter`). **git 에 없다** — 아래대로 각자 세운다 |

## 다른 PC 에서 준비하기 (직접 돌려 볼 때)

보기만 할 때는 필요 없습니다.

**받을 것과 준비할 것**

| 무엇 | 어디서 |
|---|---|
| 강의 자료 · 원본 프로젝트 | 공개 레포 [`beaten-by-the-market/case-projects`](https://github.com/beaten-by-the-market/case-projects/tree/kospi-charter) 의 `kospi-charter` 브랜치. 이 폴더(`kospi-charter-lecture`)와 원본(`kospi-charter`)이 나란히 있습니다(아래 1) |
| **인수인계 zip** `kospi-charter-handover-2026-11-16.zip` (약 2GB) | **강사에게 따로 받습니다.** 정관 그림 · 소집공고 원문 · 전사 결과처럼 깃허브에 올리지 않는 파일입니다 |
| DART 인증키 | [OpenDART](https://opendart.fss.or.kr) 에서 각자 신청합니다(빌려 쓰지 않습니다) |
| Windows · Claude 데스크톱 앱(유료 Claude 계정) | 사람이 직접 설치합니다(위 '처음 쓰는 분') |
| Git for Windows · Python 3.11 이상 | 없으면 Claude 가 설치합니다(아래 0) |

**차례** (빈 폴더에서 Claude Code 를 열고 시키면 됩니다. 1 에서 `kospi-charter-lecture` 폴더가 생긴 뒤로는 그 폴더에서. 명령은 0 만 PowerShell, 나머지는 Git Bash 기준)

0. Git · Python 이 없으면 winget 으로 설치합니다(`git --version` · `python --version` 으로 확인). Git 설치 중 Windows 가 허용을 물으면 사람이 '예'를 누릅니다.
   ```powershell
   winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
   winget install --id Python.Python.3.13 -e --accept-source-agreements --accept-package-agreements --override "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1"
   ```
   Python 은 PATH 에 넣도록(`PrependPath=1`) 설치합니다. 설치 직후에는 `git` · `python` 이 새로 연 창에서만 잡히므로, 안 잡히면 Claude 앱을 껐다 켜고 같은 폴더에서 "이어서 준비해 줘"라고 합니다.
1. case-projects 에서 두 폴더(`kospi-charter` · `kospi-charter-lecture`)만 받습니다.
   ```bash
   git clone --depth 1 --filter=blob:none --sparse -b kospi-charter https://github.com/beaten-by-the-market/case-projects
   git -C case-projects sparse-checkout set kospi-charter kospi-charter-lecture
   cd case-projects/kospi-charter-lecture
   ```
   이후 명령은 모두 이 `kospi-charter-lecture` 폴더에서 합니다.
2. 원본 `kospi-charter` 를 강의 사본 자리 `work/part1/kospi-charter` 로 복사합니다. 받은 원본은 그대로 두고 사본만 지우고 다시 받습니다.
   ```bash
   mkdir -p work/part1 && cp -r ../kospi-charter work/part1/
   ```
3. 인수인계 zip 을 풉니다(파일마다 sha256 을 확인합니다).
   ```bash
   cd work/part1/kospi-charter
   python -m pip install -r requirements.txt
   python -X utf8 scripts/s00_handover.py unpack <zip 경로>
   cd ../../..
   cp -r seed/2026-11-16/data work/part1/kospi-charter/
   ```
   마지막 줄은 11/16 에 받아 둔 공시 목록을 사본에 넣는다. 오늘 OpenDART 에 다시 물으면 11/16 뒤에 정정공시를 낸 회사는 최종본 접수일이 11/16 뒤가 되어 1년 창에서 빠진다
   (2026-12-13 시험: 캐시 없이 3,333사 · 넣으면 원본과 같은 3,349사).
4. `work/part1/kospi-charter/.env.example` 을 `.env` 로 복사하고 메모장으로 엽니다(`notepad work/part1/kospi-charter/.env`). 사람이 `DART_API_KEY=` 뒤에 본인 키를 붙여 넣고 저장합니다. 키는 Claude 대화창에 붙여 넣지 않습니다.
5. 준비 확인: `python -X utf8 scripts/s00_handover.py check` — 모두 ○ 면 됩니다.
6. 2부도 돌릴 거면, **1부를 돌리기 전에** 사본을 하나 더 만들어 둡니다(`work/part2` 폴더를 먼저 만들어야 그 안에 `kospi-charter` 로 들어간다).
   ```bash
   mkdir -p work/part2 && cp -r work/part1/kospi-charter work/part2/
   ```

**돌리기** — `kospi-charter-lecture` 폴더에서

* 1부: `python -X utf8 lecture/reset_set.py --apply` → `bash part1/run_p1a.sh` → 서브에이전트 → `bash part1/run_p1b.sh` → 서브에이전트 → `bash part1/run_p1c.sh` (끝에 14사 확인). 서브에이전트 차례는 Claude 에게 "멈춘 단계의 지시.md 대로 서브에이전트로 해 줘"라고 말합니다. 단계별 설명은 `lecture/강의안내.md` 1부.
* 2부: `bash part2/run_p2a.sh` → 서브에이전트 → `bash part2/run_p2b.sh` → 서브에이전트 → `bash part2/run_p2c.sh`. `lecture/강의안내.md` 2부.
* 다 돌린 뒤 `python -X utf8 lecture/make_viewer.py` 로 단계별 보기를 내 결과로 다시 만들 수 있습니다.

**걸리는 시간** (2026-12-13 저녁, case-projects 에서 받은 그대로 새 폴더에서 1부 · 2부 차례로 시험)

* 준비(1 ~ 6): 약 3분 20초 — 원본 받기 · zip 풀기 · 2부 사본 복사. 사본 하나가 약 2.7GB.
* 1부: 사람 손 빼고 약 5분(`run_p1a` 4분 · `p1b` 9초 · `p1c` 20초) + 서브에이전트 두 차례(전사 15쪽씩 2묶음 약 3분 · 판별 3묶음 약 2분).
  앞선 소집공고 원문 받기는 s09i 13건 10초 · s09j 32건 25초 — 지운 14사 것만 받는다.
* 1부 결과: 14사 모두 원래 판정과 같고, 세 결과표(코스피 825 · 사업보고서 없는 회사 52 · 코스닥 1,784)의 태그 · 지금 태그가 원본과 전부 같았다. 다른 칸은 다시 판별한 14사의 설명 글뿐.
* 2부: 사람 손 빼고 약 3분(`run_p2a` 1분 52초 · `p2b` 17초 · `p2c` 40초) + 서브에이전트 두 차례(리츠 2사 27초 · 안건 3묶음과 전년도 정관 3사를 함께 맡겨 43초).
  앞선 소집공고 원문 받기는 s09i 6건 4초 · s09j 7건 6초 — 지난 기준일 뒤에 새로 나온 공고만 받는다. 나머지는 대상 목록을 새로 쓸 때 지난번 '절 없음' 표시(s09i 91 · s09j 1,215)를 이어받는다.
  (2026-12-13 밤, 커밋 2d6dcab7 로 고친 뒤 다시 잰 것. 고치기 전에는 이 표시를 옮기지 않아 s09j 가 원문 1,214건을 16분 동안 다시 받았고 2부가 약 20분 걸렸다. 결과는 같다.)
* 2부 결과: 강의 사본에서의 예행과 같다 — 소집공고 272 · 안건 이어받음 350 + 새로 판별 3 · 작년 대비 같음 2,660 · 빠짐 1. 결과표의 태그 · 지금 태그 전부 같음.

**주의**

* **DART 는 IP 단위로 막습니다.** 같은 사무실(같은 인터넷 주소)에서 여러 대가 동시에 돌리지 마세요. 한 대가 받는 양은 수십 건이지만 여럿이 겹치면 한꺼번에 막힐 수 있습니다.
* Claude API 는 쓰지 않습니다. 전사 · 판별은 Claude Code 대화 안에서 서브에이전트가 합니다(사용 한도에 걸리면 기다렸다가 이어서).
* `lecture/reset_set.py` 는 이 폴더의 `work/` 아래 사본에서만 지웁니다.
