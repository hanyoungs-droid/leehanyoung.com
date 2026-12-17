-- 방문 기록. 개별 요청이 아니라 하루 단위 합계만 저장한다. IP와 쿠키는 저장하지 않는다.
CREATE TABLE IF NOT EXISTS hits (
  day TEXT NOT NULL,      -- 한국 시간 기준 날짜 (YYYY-MM-DD)
  path TEXT NOT NULL,     -- 페이지 경로. 없는 주소는 '(404)' 하나로 합친다
  kind TEXT NOT NULL,     -- browser | ai_agent | ai_search | ai_training | search | other_bot | script
  bot TEXT NOT NULL,      -- 봇 이름. 브라우저는 빈 문자열
  country TEXT NOT NULL,  -- 두 글자 국가 코드
  n INTEGER NOT NULL,
  PRIMARY KEY (day, path, kind, bot, country)
);

-- 하루 방문자 수 계산용. 매일 바뀌고 다음 날 지워지는 값과 섞어 만든 해시라 되돌릴 수 없다.
CREATE TABLE IF NOT EXISTS uniq (
  day TEXT NOT NULL,
  kind TEXT NOT NULL,
  h TEXT NOT NULL,
  PRIMARY KEY (day, kind, h)
);

-- 유입 경로 (사람 방문만, 외부 사이트만)
CREATE TABLE IF NOT EXISTS refs (
  day TEXT NOT NULL,
  host TEXT NOT NULL,
  n INTEGER NOT NULL,
  PRIMARY KEY (day, host)
);

-- 머무른 시간 (브라우저가 페이지를 떠날 때 보낸 값의 합계)
CREATE TABLE IF NOT EXISTS dwell (
  day TEXT NOT NULL,
  path TEXT NOT NULL,
  n INTEGER NOT NULL,
  secs INTEGER NOT NULL,
  PRIMARY KEY (day, path)
);

CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v TEXT NOT NULL
);
