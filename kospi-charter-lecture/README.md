# kospi-charter 강의

[kospi-charter](https://github.com/beaten-by-the-market/case-projects/tree/main/kospi-charter)(코스피 상장회사 정관의 결산배당 기준일 판별) 강의 자료입니다.
코딩을 모르는 분을 대상으로, 단계마다 **무엇이 받아지고, 어디에 생기고, 어떻게 생겼는지**를 보여 줍니다.

* **1부: 올해 어떻게 했나.** 코스피 14사의 받은 것을 지우고, 기준일 2026-11-16 으로 처음부터 다시 받아 같은 판정이 나오는지 봅니다.
* **2부: 내년에 새 인수자는 어떻게 하나.** 기준일만 2026-12-12 로 옮겨 다시 돌리면, 새로 나온 공시만 받고 나머지는 이어받는 모습을 봅니다.

## 바로 보기

웹에서 바로 보기: https://beaten-by-the-market.github.io/case-projects/kospi-charter-lecture/lecture/단계별보기.html
(같은 파일 [`lecture/단계별보기.html`](lecture/단계별보기.html)을 내려받아 크롬으로 열어도 됩니다.) **단계마다 Claude 앱에 입력할 말**(파란 상자, 복사 버튼)과 먼저 돌려 본 결과가 있습니다. 직접 돌릴 때는 0-1 준비만 이 웹 판으로 하고, 그다음은 각자 PC 에 생기는 내 PC 판(`lecture/단계별보기_내PC.html`)으로 이어 갑니다. 1부 · 2부 단계마다 받은 파일의 실제 내용(공시 목록 응답 · 정관 글 · 쪽 그림 · 표 · 대비표)과 업무 흐름 도식이 페이지 안에 들어 있어, 인터넷이 없어도 그대로 보입니다. 단계마다 있는 '열기' 링크는 각자 PC 의 `work/` 사본을 가리켜, 웹에서는 열리지 않습니다.
강의 진행 안내는 [`lecture/강의안내.md`](lecture/강의안내.md)에 있습니다.

## 처음 쓰는 분 (코딩도 Claude 도 처음일 때)

**보기만 할 때**는 위 '바로 보기' 주소를 크롬으로 열면 됩니다. 설치할 것이 없습니다.

**직접 돌려 볼 때**도 명령어는 직접 치지 않습니다. 아래 '다른 PC 에서 준비하기'는 Claude 가 읽고 하는 차례이고, 사람은 Claude 가 못 하는 것만 합니다.

**본인이 하는 것**

| 무엇 | 어떻게 |
|---|---|
| Claude 데스크톱 앱 | https://claude.ai/download 에서 받아 설치하고, 유료 Claude 계정(Pro · Max 또는 회사 계정)으로 로그인합니다. **직접 설치하는 프로그램은 이것 하나**입니다. Git · Python 은 Claude 가 설치합니다 |
| DART 인증키 | [OpenDART](https://opendart.fss.or.kr) 회원가입 → '인증키 신청'. 본인 명의로, 강의 전날 미리 받아 둡니다 |
| 인수인계 zip | [Google Drive 에서 내려받아](https://drive.google.com/file/d/1z_emv-B8XQLAH56qw53FuQ2hITYIYMmk/view?usp=sharing) PC 에 둡니다(약 1.9GB, 풀지 않습니다). '바이러스 검사를 할 수 없습니다'가 나오면 '무시하고 다운로드' |
| 빈 폴더 | `C:\실습` 처럼 **C 드라이브 바로 아래, 이름에 띄어쓰기 없는 폴더**를 만듭니다. 바탕화면 · 문서는 OneDrive 로 동기화되는 PC 가 있어(파일 10만 개 · 약 8GB) 피합니다. 디스크는 약 8GB 가 필요합니다 |
| 키 넣기 | Claude 가 `.env` 파일을 메모장으로 열어 주면 `DART_API_KEY=` 뒤에 키를 붙여 넣고 저장합니다. **키는 대화창에 붙여 넣지 않습니다** |
| 허용 · 설치 창 | Claude 가 명령을 돌려도 되는지 물으면 읽어 보고 허용합니다. Git 을 설치할 때 Windows 가 '이 앱이 디바이스를 변경하도록 허용하시겠어요?'라고 물으면 '예' |

**Claude 에게 하는 말** — 단계별 보기의 파란 상자에 그대로 있습니다(30단계, 한 단계에 한 번 입력)

1. 준비(0-1): 앱의 Code 탭에서 빈 폴더를 고르고
   > https://github.com/beaten-by-the-market/case-projects/tree/main/kospi-charter-lecture 의 README 에 있는 '다른 PC 에서 준비하기'대로 이 폴더에 준비해 줘. Git · Python 이 없으면 먼저 설치해 줘. 인수인계 zip 은 (zip 위치)에 있어. 키는 내가 .env 에 직접 넣을게.
2. 준비가 끝나면 Claude 앱에서 **폴더를 `case-projects\kospi-charter-lecture` 로 다시 엽니다.** 이 폴더의 `CLAUDE.md` 가 Claude 에게 강의 진행법을 알려 줍니다.
3. 그다음은 단계별 보기를 위에서부터 따라가며 **"0-2 단계 해 줘"**, **"0-3 단계 해 줘"**, **"1-1 단계 해 줘"** … **"2-13 단계 해 줘"** 를 하나씩 입력합니다.
   Claude 가 그 단계를 돌리고(서브에이전트 단계는 서브에이전트까지 띄워 기다린다), 받은 것과 **먼저 돌린 결과와 같은지**, 다음에 입력할 말을 알려 줍니다.
4. 내 결과는 **`lecture/단계별보기_내PC.html`**(내 PC 판)에 나옵니다. Claude 에게 "단계별 보기 열어 줘"라고 하면 열어 주고, 단계가 끝날 때마다 몇 초 안에 스스로 새로고침됩니다. **0-2 부터는 이 내 PC 판을 보며 따라 합니다** — 웹 판은 0-1 준비와, 먼저 돌려 본 결과와 견줄 때 봅니다(웹 판의 파일 · 폴더는 열리지 않습니다).

**알아 둘 것**

* 사용 한도에 걸리면 기다렸다가 "이어서 해 줘"라고 합니다. 하던 자리에서 이어 갑니다.
* 회사 PC 에서 프로그램 설치가 막혀 있으면, 전산 담당에게 Git for Windows 와 Python 3.11 이상 설치를 부탁합니다.
* 걸리는 시간: 준비는 프로그램 설치를 빼고 약 4분, 1부(14단계)는 서브에이전트까지 약 15분, 2부(13단계)는 약 5분입니다(아래 '걸리는 시간'). 여기에 단계마다 입력하고 결과를 보는 시간이 더해집니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| `CLAUDE.md` | Claude 가 이 폴더에서 지킬 것 — "N-M 단계 해 줘"를 받으면 `lecture/step.py N-M` 을 돌리고, 서브에이전트 차례면 출력된 지시대로 띄운다 |
| `lecture/` | 강의 안내 · 단계별 보기(html)와 그것을 만드는 스크립트 · **단계 하나 돌리기(`step.py`, 30단계 정의)** · 먼저 돌려 본 기록(`ref_logs/`, 내 결과와 견줄 기준) · 시연 세트 14사(`lecture_set.csv`) · 세트 지우기(`reset_set.py`) · 결과 확인(`check_set.py`) · 웹에서 여는 대시보드 사본(`site_reset/` 세트를 뺀 것 · `site_part1/` 1부 결과 · `site_part2/` 2부 결과, 만드는 스크립트 `make_site_copy.py`) |
| `part1/` · `part2/` | (진행자용) 단계를 묶어 한꺼번에 돌리는 스크립트. 서브에이전트 차례에서 멈춘다 — `a` → 서브에이전트 → `b` → 서브에이전트 → `c` |
| `run_logs/part1` · `part2` | 묶음 스크립트 예행 때의 실행 기록. `run_logs/steps/` 는 `step.py` 가 내 PC 에서 쓰는 기록(git 에 없음) |
| `seed/2026-11-16/` · `seed/2026-12-12/` | 기준일 11/16 · 12/12 에 받아 둔 OpenDART 공시 목록 응답 · KIND 상장회사 목록(7MB · 1.4MB, 공개 데이터). 원본은 깃허브에 넣지 않는 캐시라, 이것이 없으면 나중에 돌릴 때 그 사이 정정공시 · 상장 변동으로 목록이 달라진다. 11/16 은 준비(아래 3)에서, 12/12 는 2-2 단계에서 사본에 넣는다 |
| `work/` | 강의 사본 두 개(`part1/kospi-charter` · `part2/kospi-charter`). **git 에 없다** — 아래대로 각자 세운다 |

## 다른 PC 에서 준비하기 (직접 돌려 볼 때)

보기만 할 때는 필요 없습니다.

**받을 것과 준비할 것**

| 무엇 | 어디서 |
|---|---|
| 강의 자료 · 원본 프로젝트 | 공개 레포 [`beaten-by-the-market/case-projects`](https://github.com/beaten-by-the-market/case-projects) 의 `main` 브랜치. 이 폴더(`kospi-charter-lecture`)와 원본(`kospi-charter`)이 나란히 있습니다(아래 1) |
| **인수인계 zip** `kospi-charter-handover-2026-11-16.zip` (약 1.9GB) | **[Google Drive 에서 받습니다](https://drive.google.com/file/d/1z_emv-B8XQLAH56qw53FuQ2hITYIYMmk/view?usp=sharing).** 정관 그림 · 소집공고 원문 · 전사 결과처럼 깃허브에 올리지 않는 파일입니다 |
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
   git clone --depth 1 --filter=blob:none --sparse https://github.com/beaten-by-the-market/case-projects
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
4. 준비가 됐는지 기록합니다(단계 0-1).
   ```bash
   python -X utf8 lecture/step.py 0-1
   ```
   '준비됨'이 나오면 사람에게 이렇게 안내하고 멈춥니다: "Claude 앱에서 폴더를 `case-projects\kospi-charter-lecture` 로 다시 열고 **'단계별 보기 열어 줘'**라고 하세요. 열린 내 PC 판에서 0-2 단계부터 파란 상자의 말을 입력합니다."
   키 넣기(0-2) · 준비 확인(0-3) · 2부 사본 만들기(2-1)는 그 단계에서 `step.py` 가 한다.

**돌리기** — `kospi-charter-lecture` 폴더에서

* **한 단계씩 (강의)**: `python -X utf8 lecture/step.py 1-1` … `2-13`. 직원은 Claude 에게 "1-1 단계 해 줘"라고만 한다(`CLAUDE.md`). 단계는 차례대로만 돌고, 끝날 때마다 `lecture/단계별보기_내PC.html` 을 내 결과로 다시 만든다.
  서브에이전트 단계는 `step.py` 가 띄울 서브에이전트와 그 프롬프트를 출력한다 → 띄운 뒤 `python -X utf8 lecture/step.py 1-5 --finish`. 목록은 `--list`, 다시 하려면 `--redo`.
* **한꺼번에 (진행자용)**: 1부 `python -X utf8 lecture/reset_set.py --apply` → `bash part1/run_p1a.sh` → 서브에이전트 → `run_p1b.sh` → 서브에이전트 → `run_p1c.sh`.
  2부는 `mkdir -p work/part2 && cp -r work/part1/kospi-charter work/part2/` 뒤 `run_p2a.sh` → 서브에이전트 → `run_p2b.sh` → 서브에이전트 → `run_p2c.sh`.
* 웹 판 단계별 보기(먼저 돌려 본 결과)는 `python -X utf8 lecture/make_viewer.py` 로 만든다. 기준 기록은 먼저 돌려 본 실행의 `run_logs/steps/` 를 `lecture/ref_logs/` 로 복사한 것.

**걸리는 시간** (2026-12-13 밤, case-projects 에서 받은 그대로 새 폴더에서 `step.py` 로 30단계를 차례로 — 이 기록이 `lecture/ref_logs/`)

* 준비(1 ~ 3): 약 4분 — 원본 받기 · 1부 사본 복사 · zip 풀기(10,362개). 사본 하나가 약 2.7GB.
* 1부: 스크립트 약 5분 + 서브에이전트 다섯 번 약 9분(전사 15쪽 3분 20초 · 분할계획서 전사 15쪽 3분 20초 · 판별 12사 + 1사 2분 · 전년도 정관 20초).
  오래 걸리는 단계는 1-8 분할계획서 받기 2분 13초 · 1-3 DART 화면 · 정관 46초 · 1-7 앞선 소집공고(s09i 13건 · s09j 32건, 지운 14사 것만) 39초.
* 1부 결과: 14사 모두 원래 판정과 같다(1-14 '다름 0').
* 2부: 스크립트 약 3분(2-1 사본 복사 31초 포함) + 서브에이전트 세 번 약 1분 30초(리츠 2사 · 안건 3사 · 전년도 정관 3사).
  앞선 소집공고 원문은 s09i 6건 · s09j 7건만 받는다 — 대상 목록을 새로 쓸 때 지난번 '절 없음' 표시(s09i 91 · s09j 1,215)를 이어받는다
  (커밋 2d6dcab7 로 고침. 고치기 전에는 s09j 가 원문 1,214건을 16분 동안 다시 받았다).
* 2부 결과: 소집공고 272 · 안건 이어받음 350 + 새로 판별 3 · 작년 대비 같음 2,660 · 빠짐 1.
* 먼저 돌린 결과와 견주기: 같은 단계라도 서브에이전트가 옮겨 쓴 글자 수 · 설명 글은 매번 조금 다르다(견주지 않는다). 태그 · 건수가 같으면 '같음'.

**주의**

* **DART 는 IP 단위로 막습니다.** 같은 사무실(같은 인터넷 주소)에서 여러 대가 동시에 돌리지 마세요. 한 대가 받는 양은 수십 건이지만 여럿이 겹치면 한꺼번에 막힐 수 있습니다.
* Claude API 는 쓰지 않습니다. 전사 · 판별은 Claude Code 대화 안에서 서브에이전트가 합니다(사용 한도에 걸리면 기다렸다가 이어서).
* `lecture/reset_set.py` 는 이 폴더의 `work/` 아래 사본에서만 지웁니다.
