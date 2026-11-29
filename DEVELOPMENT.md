# 병원한걸음 개발 문서 (다음 세션 인계용)

> 혼자 병원 가는 어르신·교통약자를 위한 **동행 신청 안내 + 한 걸음 음성 길안내** 모바일 웹앱
> 2026 전국 청소년 AI 경진대회 출품작 (병원한걸음팀, 중등부) · 기획서: `전국청소년AI경진대회_병원한걸음01.pdf`
> 마지막 정리: 2026-11-28

---

## 0. 지금 바로 알아야 할 것 (TL;DR)

| 항목 | 내용 |
|---|---|
| 배포 주소 | https://20140625jian-svg.github.io/hangeoreum/ (GitHub Pages, `main` 브랜치 루트) |
| QR | `qr.png` (앱 주소) · `qr.html` (발표용 큰 QR) |
| 저장소 | https://github.com/20140625jian-svg/hangeoreum (공개) |
| 로컬 폴더 | `~/Desktop/병원한걸음` |
| 기술 | 빌드 없는 순수 HTML/CSS/JS (`index.html` + `style.css` + `app.js` + `route.js` + `config.js`), 지도 Leaflet 1.9.4(unpkg) |
| 실행(로컬) | `python3 server.py` → http://localhost:8000 (`.env` 의 키로 버스·AI 기능 켜짐) |
| 배포 | `git push origin main` → 1~2분 뒤 Pages 반영. **`index.html` 의 `?v=숫자` 를 올려야** 휴대폰 캐시가 새 파일을 받음 |
| 한 파일 버전 | `handoff/병원한걸음_한파일.html` (CSS·JS·지하철 자료 모두 포함, 보관·제출용) |
| 앱 형식 | **PWA**: `manifest.webmanifest`·`sw.js`·`icons/` — 홈 화면에 설치하면 전체 화면 앱, 오프라인에서도 기본 화면, 아이콘 길게 누르면 바로가기(`?go=talk|stops|near|sos`) |

---

## 1. 무엇을 하는 앱인가

기획서의 3단계 흐름을 그대로 구현:
1. **방문 준비** — 말로 "분당서울대병원 처음 가는데 보행기 쓰고 접수도 도와줄 사람 필요해요" → AI(또는 규칙)가 **병원·첫 방문·이동 도움·접수 도움** 4가지로 정리 → 성남시 병원동행 신청 안내
2. **가는 길** — GPS + 나침반 화살표 + 음성. 기본 경로: 미금역 엘리베이터 → 미금역3번출구(마을) 정류장 → 마을버스 7-1번 → 서울대병원 정류장 → 1동 출입구. 다른 목적지는 버스·지하철 경로를 찾아 단계별 안내
3. **병원 안** — 처음오신 창구까지 한 단계씩, 진료 순서(접수→대기→진료→수납→약→다음 예약), 직원에게 보여 주는 큰 글씨 카드

UI 원칙: **한 화면에 할 일 하나, 큰 글씨, 큰 버튼, 모든 안내를 한국어 음성으로**, 소리·센서·마이크가 없어도 버튼만으로 끝까지 진행 가능.

---

## 2. 파일 구조

```
manifest.webmanifest · sw.js · icons/   PWA(앱 설치·오프라인). sw.js 의 CACHE 이름을 바꾸면 저장본 갱신
index.html        화면 뼈대(상단바·단계바·main·dock·오버레이: 도움카드/119/설정). ?v= 캐시 번호
style.css         전체 스타일 (토큰: --primary #0b5d4b, --accent #ffcf3f …, 다크모드 지원)
app.js            앱 전체 로직(약 3,400줄, 한 IIFE 안). 섹션별 주석 "// ───── 제목 ─────"
route.js          window.ROUTE: 동행 신청처, 택시 콜, 기본 경로(outdoor/indoor 단계), insidePlaces(현장 답사 자료 자리)
config.js         window.HG_CONFIG.apiBase (Cloudflare Worker 주소 넣는 곳, 지금은 비어 있음)
server.py         (선택) 파이썬 표준 라이브러리 서버: 정적 파일 + /api/* 중계 (.env 키 사용)
worker.js         (선택) Cloudflare Worker 판 중계 서버 (아직 배포 안 함)
subway.json       수도권 전철 노선·역 순서·좌표 (OSM 에서 생성, 약 200KB)
tools/build_subway.py  Overpass 원본 → subway.json 변환기
family.html       보호자용 실시간 위치 보기(암호화된 위치를 ntfy.sh 에서 받아 지도에 표시)
qr.png / qr.svg / qr.html   앱 QR
qr-setup-bus.png  ⚠️ 팀원용 버스 키 설정 QR (키 포함! .gitignore 됨, 공유 금지)
.env              ⚠️ DATA_GO_KR_KEY=… (공공데이터포털 키, .gitignore 됨)
README.md         기능 설명(사용자용)
handoff/          인계 파일(한 파일 HTML, 이 문서 사본)
```

브랜치: `main`(배포) · `wip/extra-features`(로컬만: 사용자 테스트 기록·발표 시연·PWA 홈 화면 설치. 사용자가 보류함 → §9)

---

## 3. app.js 구조

한 파일, 한 IIFE. 주요 개념:

- **상태** `state` (screen, slots, outIdx, inIdx, dest, sound, rate, demo …) → `save()` 로 localStorage(`hg:` 접두사)에 저장
- **화면 전환** `go(name)` → `render()` 가 `{ name: renderXxx }` 표에서 그림. `openScreen(name)` 은 돌아갈 곳(`backOf`) 기억
- **화면 목록**: `home, talk, confirm, apply, pick, howto, outdoor, indoor, done, near, stops, ride, inside, doctor, guardian, plan, taxi, where, lang, mictest, perm`
- **경로** `RT()` → `{outdoor:[단계], indoor:[단계]}`
  - `state.dest == null` → `route.js` 기본 경로(분당서울대)
  - `state.dest.plan.legs` → 여러 구간(걷기/버스/지하철) 경로
  - `state.dest.plan`(routeId 형식) → 한 번에 가는 버스 경로(걷기→버스→걷기)
  - 그 외 → 직선 걷기 1단계 (900m 이하에서만 쓰임)
- **단계 type**: `walk`(GPS 화살표), `bus`(실시간 도착·정거장 남은 수), `subway`(역 목록·‘한 역 지났어요’ 버튼, `renderSubwayStep`)

### 주요 섹션 (app.js 안 주석 제목으로 찾기)
| 섹션 | 하는 일 |
|---|---|
| 목소리 | `speak(text,{force,lang})` 자연스러운 기기 음성 고르기·문장 나눠 읽기, 서버 TTS(gpt-4o-mini-tts) 선택, `hg:spoken` 이벤트 |
| 음성 인식 | `listen(onText, trigger, {prompt, quiet})` 큰 "말씀하세요" 화면, 띵 소리, 말 중간 3.2초 쉼 허용, 실패 시 `typeFallback`(키보드 받아쓰기) |
| AI 방문 조건 해석 | `localParse`(규칙) / `aiParse`(서버 GPT-4o-mini) → 4슬롯 |
| 화면 2: 야외 GPS | `startGPS/startDemo/startCompass`, `paintArrow`(누적 각도·나침반 고리), `updateNavUI`(도착 판정·방향 음성) |
| 버스 실시간 | `busArrivals/busStopsNear/routeStations`(키 있으면 브라우저→공공데이터 직접, 없으면 server.py), 7-1 카드, `startRide7` |
| 🚏 버스 정류장 안내 | 주변 정류장·지금 계신 정류장·도착 정보·`openRide`(내릴 곳까지 정거장 안내) |
| 🚇 지하철역 안내 | Photon 으로 가까운 역, Overpass 로 출구·엘리베이터 |
| 먼 곳은 '어떻게 갈까요?' | `guideTo(dest)` 900m 넘으면 `howto` 화면, `findDirectBuses`, 카카오맵/네이버 지도 링크 |
| 🚇 앱 안에서 지하철 길찾기 | `loadMetro/findMetroPlans/metroLegs/renderSubwayStep` |
| 병원 검색 | `searchHosp`(진료과·약국: 주변 병원 목록 필터, 이름: 줄임말·오타·Photon→Nominatim) |
| 병원 안 안내 | `VISIT_STEPS`(진료 순서), `INSIDE_PLACES`(+ route.js insidePlaces 덮어쓰기) |
| 보호자 | 번호 기기 저장, `notifyGuardians` (sms: 링크·전화·공유), 실시간 위치(AES-GCM 암호화 → ntfy.sh → family.html) |
| 진료 메모 | 연속 받아쓰기 → `localSummary`(규칙·쉬운 말 사전) 또는 서버 GPT 요약 |
| 기타 | 119(tel:119 + 위치 문장), 택시 카드, 출발 시간 계산(.ics), 외국어·필담 카드, 사진으로 표지판 읽기(Tesseract.js), 마이크 시험, 권한 화면, 처음 화면·☰ 메뉴·글씨 크게 |

### localStorage 키 (`hg:` 접두사)
`screen slots outIdx inIdx dest sound rate voiceURI demo reduce big permDone trip visitStep subCur plan homeMin lang2 handsfree guardians gopts gsent liveKey liveOn busKey`
- "처음부터 다시"(`resetAll`)에도 남기는 것: `permDone guardians gopts busKey`

---

## 4. 외부 자료·API

| 용도 | 출처 | 키 | 비고 |
|---|---|---|---|
| 지도 타일 | OpenStreetMap + Leaflet | 없음 | |
| 장소·병원 검색 | Nominatim | 없음 | **1초 1회 예절**. 많이 부르면 IP 403 (개발 중 실제로 막힘) |
| 이름 검색·역·정류장 근처 | Photon (komoot) `/api`, `/reverse?osm_tag=` | 없음 | CORS 허용, 이름 부분일치는 약함 |
| 출구·엘리베이터·노선 | Overpass (overpass-api.de / maps.mail.ru / private.coffee) | 없음 | 자주 바쁨(502/504) → 여러 곳 차례로 시도 |
| 버스 도착·정류장·노선 | 경기도 버스정보 v2 (`apis.data.go.kr/6410000/...`) | **data.go.kr 키** | 브라우저에서 직접 호출 가능(CORS 허용 확인) |
| 병원·응급실 | 국립중앙의료원 (`apis.data.go.kr/B552657/...`) | data.go.kr 키 + **활용신청 필요** | 지금 키로는 "등록되지 않은 서비스키(30)" → OSM 으로 대체 중 |
| AI 해석·요약·TTS·사진 | OpenAI (gpt-4o-mini, gpt-4o-mini-tts) | `OPENAI_API_KEY` | server.py 에서만. 없으면 규칙·기기 음성으로 동작 |
| 보호자 실시간 위치 | ntfy.sh | 없음 | 암호문만 올라감(열쇠는 링크 # 뒤) |
| 글자 읽기(OCR) | Tesseract.js 5.1.1 (jsDelivr) | 없음 | 처음에 한국어 사전 내려받음 |
| 지하철 노선 | OSM → `subway.json` (tools/build_subway.py) | 없음 | ODbL 출처 표기 필요 |

사용한 경기도 버스 API (v2, `format=json`):
- `busstationservice/v2/getBusStationAroundListv2?x=&y=` 주변 정류장
- `busarrivalservice/v2/getBusArrivalListv2?stationId=` 정류장 도착 정보
- `busrouteservice/v2/getBusRouteListv2?keyword=` 노선 검색
- `busrouteservice/v2/getBusRouteStationListv2?routeId=` 노선 정류장 순서

확인된 값: 7-1번 routeId `241222004`, 미금역3번출구(마을) `206000852`, 서울대병원(회차) `206000261`.

---

## 5. 🔐 키와 개인정보 (꼭 지킬 것)

- **저장소는 공개**. 키를 앱 파일·커밋에 절대 넣지 않기. 커밋 전 확인:
  `git diff --cached | grep -c "<키 앞 8글자>"` → 0 이어야 함
- 버스 키는 **각 휴대폰 localStorage 에만**: `qr-setup-bus.png`(주소 `#busKey=…`)를 찍으면 저장 후 주소창에서 지워짐, 또는 ⚙︎ 설정에 입력
- `.env`, `qr-setup*` 는 `.gitignore`
- 보호자 번호·진료 메모·위치는 기기에만. 진료 메모는 저장 안 함, 소리 파일 안 만듦
- 시연·시험은 가상 정보만 (기획서 원칙)

---

## 6. 로컬 실행·시험 방법

```bash
cd ~/Desktop/병원한걸음
python3 server.py          # http://localhost:8000
```
- 휴대폰 크기 화면으로 확인(375×812). GPS·마이크·나침반은 미리보기 브라우저에서 막히므로 **가짜 값**으로 시험:
  - 위치: `navigator.geolocation.getCurrentPosition = ok => ok({coords:{latitude:37.3502, longitude:127.109, accuracy:10}})`
  - 이동: `watchPosition` 을 바꿔 콜백을 직접 호출
  - 나침반: `deviceorientation` 이벤트에 `webkitCompassHeading` 넣어 dispatch
  - 음성 인식: `webkitSpeechRecognition.prototype.start` 를 바꿔 `onresult/onend` 직접 호출
- ⚙︎ 설정 → **시연 모드**: GPS 없이 걸어가는 것처럼 움직임
- 맥 python.org 파이썬 인증서 문제는 server.py 가 `/etc/ssl/cert.pem` 으로 해결

## 7. 배포 순서

1. `index.html` 의 `?v=` 숫자 올리기 (모든 css/js 동시에). 큰 변경이면 `sw.js` 의 `CACHE` 이름도 올리기
2. 키 유출 확인 → `git add -A && git commit && git push origin main`
3. `gh api repos/20140625jian-svg/hangeoreum/pages/builds/latest --jq .status` 가 `built` 될 때까지 기다리기
4. `curl -s https://20140625jian-svg.github.io/hangeoreum/app.js?v=N | grep -c 새함수이름` 로 반영 확인
5. 한 파일 HTML 다시 만들기(§8)

## 8. 한 파일 HTML 다시 만들기

`handoff/병원한걸음_한파일.html` 은 index.html 에 style.css·config.js(+`window.SUBWAY_DATA`)·route.js·app.js 를 그대로 넣은 것. 만드는 파이썬 조각은 이 문서 작성 세션에서 사용(정규식으로 `<link …style.css>`·`<script src=…>` 를 내용으로 바꿈). 한 파일 버전은 `api/*`(server.py) 가 없어 AI·서버 기능은 꺼지고, 나머지는 동작. 위치·마이크는 https 또는 localhost 에서만 됨.

---

## 9. 진행 중 / 보류 중인 작업

### (A) 앱 안 지하철 길찾기 — **배포 완료**
- `subway.json`: Overpass 에서 수도권(37.15~37.80, 126.55~127.35) `route=subway|light_rail|train` 관계를 받아 `tools/build_subway.py` 로 변환. 노선(방향별) 204개, KTX/ITX/무궁화/새마을 제외
  - 다시 만들기: maps.mail.ru Overpass 가 가장 잘 됨
    `rel["route"~"^(subway|light_rail|train)$"](37.15,126.55,37.80,127.35)->.r;.r out body;node(r.r);out body;`
- 알고리즘(`findMetroPlans`): 출발 1.3km·도착 1.3km 안의 역(없으면 버스로 갈 수 있는 역) → 같은 노선 방향(역 순서 i<j)이면 직행, 아니면 1번 환승(같은 역 이름) → 걷기·대기 4분·역당 2.3분·환승 7분으로 시간 추정
- 시험: 수지구청 → 강남역 = 🚶80m → 🚇 신분당선 수지구청→강남(8역, 신사 방면) → 약 28분 ✅
- 안내 단계: 역까지 걷기(엘리베이터 출구) → 지하철(방면·남은 역·‘한 역 지났어요’) → (환승) → 걷기
- **할 일**: 환승역 엘리베이터 안내, 2호선 순환 구간 넘어가기, 2번 환승, 실시간 열차 시간(서울시 실시간 지하철 API: 키 + http 라 중계 서버 필요)

### (B) `wip/extra-features` 브랜치 (로컬만, 사용자가 배포 보류)
- 🧪 사용자 테스트 기록(참가자 번호, 잘못 간 횟수·도움 요청·도착 시각 자동 기록, CSV)
- 🎬 발표 자동 시연(14장면)
- (📲 PWA 는 main 으로 옮겨 배포 완료)
- main 이 많이 앞서 있으므로 합칠 때는 기능별로 골라 옮기기(cherry-pick 보다는 해당 블록 이식)

### (C) 남은 아이디어·할 일
- **현장 답사 자료 넣기**: route.js 좌표(미금역 엘리베이터·1동 입구), 실내 표지판 문구, `verified:true`, `insidePlaces`
- 비어 있는 공식 정보: 성남시 병원동행 신청 **전화번호**, 성남시 교통약자 콜택시 번호(지금은 경기도 1666-0420)
- 국립중앙의료원 API 활용신청 → 병원·응급실·응급실 빈 침대
- ODsay 대중교통 API(웹 키, 도메인 제한) → 버스↔버스 환승·지하철 시간까지 정확히 (사용자에게 방법 안내함, 아직 키 없음)
- Cloudflare Worker(`worker.js`) 배포 → 휴대폰에서 OpenAI 기능, 키 없이 버스(사용자가 로그인 보류)
- 약 봉투 사진 읽기·약 알림, 넘어짐 감지, 길 벗어남 알림, 코드 파일 나누기(app.js 3,400줄)

---

## 10. 사용자(팀)와 일하는 방식 메모

- 사용자는 짧게 말함("QR 줘", "커밋 푸시해", "ㄴㄴㄴ"=아니/멈춰). **"추천"은 '추천해 줘'일 수 있으니 바로 만들지 말고 확인**
- 요청마다 끝에 **QR(qr.png)을 보내 주기**를 자주 원함
- 배포 전 커밋·푸시 여부를 물으면 "다 같이 / 일부만"을 확인
- 실제 휴대폰 시험은 사용자가 함 → 무엇을 확인해 달라고 할지 구체적으로 알려 주기
- 답변은 한국어, 쉬운 말, 확인한 것/못 한 것을 분명히
