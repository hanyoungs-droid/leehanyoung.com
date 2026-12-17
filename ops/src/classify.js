// 방문자 종류 분류. 봇이 스스로 밝힌 이름(User-Agent) 기준이라, 사람인 척하는 봇은 browser로 집계된다.
// 위에서부터 먼저 맞는 규칙을 쓴다.

const RULES = [
  // 사용자를 대신해 그때그때 페이지를 읽는 AI 에이전트
  ["ai_agent", "ChatGPT-User", /ChatGPT-User/i],
  ["ai_agent", "Claude-User", /Claude-User/i],
  ["ai_agent", "Perplexity-User", /Perplexity-User/i],
  ["ai_agent", "MistralAI-User", /MistralAI-User/i],
  ["ai_agent", "DuckAssistBot", /DuckAssistBot/i],
  ["ai_agent", "Gemini", /Gemini-Deep-Research|Google-NotebookLM|GoogleAgent/i],
  // AI 검색용 색인
  ["ai_search", "OAI-SearchBot", /OAI-SearchBot/i],
  ["ai_search", "Claude-SearchBot", /Claude-SearchBot/i],
  ["ai_search", "PerplexityBot", /PerplexityBot/i],
  // AI 학습용 수집
  ["ai_training", "GPTBot", /GPTBot/i],
  ["ai_training", "ClaudeBot", /ClaudeBot|anthropic-ai/i],
  ["ai_training", "Google-Extended", /Google-Extended|GoogleOther/i],
  ["ai_training", "CCBot", /CCBot/i],
  ["ai_training", "Bytespider", /Bytespider/i],
  ["ai_training", "Amazonbot", /Amazonbot/i],
  ["ai_training", "Applebot-Extended", /Applebot-Extended/i],
  ["ai_training", "Meta-ExternalAgent", /meta-externalagent|meta-externalfetcher|FacebookBot/i],
  ["ai_training", "cohere-ai", /cohere-ai|cohere-training/i],
  ["ai_training", "Diffbot", /Diffbot/i],
  ["ai_training", "AI2Bot", /AI2Bot/i],
  // 검색엔진
  ["search", "Googlebot", /Googlebot|Google-InspectionTool|Storebot-Google/i],
  ["search", "Bingbot", /bingbot|BingPreview|msnbot/i],
  ["search", "Naver Yeti", /Yeti\/|NaverBot/i],
  ["search", "Daum", /Daum(oa)?\//i],
  ["search", "DuckDuckBot", /DuckDuckBot/i],
  ["search", "Baiduspider", /Baiduspider/i],
  ["search", "YandexBot", /Yandex/i],
  ["search", "Applebot", /Applebot/i],
  ["search", "PetalBot", /PetalBot/i],
  ["search", "Yahoo Slurp", /Slurp/i],
  // 링크 미리보기, SEO 도구 등
  ["other_bot", "Facebook preview", /facebookexternalhit|facebookcatalog/i],
  ["other_bot", "KakaoTalk preview", /kakaotalk-scrap/i],
  ["other_bot", "Slack preview", /Slackbot|Slack-ImgProxy/i],
  ["other_bot", "X/Twitter preview", /Twitterbot/i],
  ["other_bot", "Discord preview", /Discordbot/i],
  ["other_bot", "Telegram preview", /TelegramBot/i],
  ["other_bot", "LinkedIn preview", /LinkedInBot/i],
  ["other_bot", "WhatsApp preview", /WhatsApp/i],
  ["other_bot", "AhrefsBot", /AhrefsBot/i],
  ["other_bot", "SemrushBot", /SemrushBot/i],
  ["other_bot", "MJ12bot", /MJ12bot/i],
  ["other_bot", "DotBot", /DotBot/i],
  ["other_bot", "GitHub", /GitHub-Hookshot|github-camo/i],
  ["other_bot", "Other bot", /bot\b|bot\/|crawl|spider|scrap|headless|phantom|monitor|uptime|preview|fetch|scan/i],
  // 스크립트·명령줄 도구
  ["script", "curl", /^curl\//i],
  ["script", "wget", /^Wget/i],
  ["script", "Python", /python-requests|python-urllib|aiohttp|httpx|scrapy/i],
  ["script", "Go", /Go-http-client/i],
  ["script", "Node", /^node|node-fetch|axios|undici|got \(/i],
  ["script", "Java", /^Java\/|okhttp|Apache-HttpClient/i],
  ["script", "Other script", /libwww|^Ruby|^PHP|PostmanRuntime|^HTTPie|^lua-|^rest-client/i],
];

export function classify(ua) {
  if (!ua) return { kind: "script", bot: "No user-agent" };
  for (const [kind, bot, re] of RULES) if (re.test(ua)) return { kind, bot };
  if (/^Mozilla\/|^Opera\//.test(ua)) return { kind: "browser", bot: "" };
  return { kind: "script", bot: "Other script" };
}
