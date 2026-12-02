# Bench 2026-12-02 (free tiers)

| category | n | success | wrong page | tiers | median s | p90 s |
|---|---|---|---|---|---|---|
| antibot | 1 | 0% | 0 | failed:1 | 204.4 | 204.4 |
| big-site | 2 | 100% | 0 | 1:1 2:1 | 61.3 | 67.9 |
| cf-challenge | 1 | 0% | 0 | failed:1 | 287.4 | 287.4 |
| lazy | 2 | 100% | 0 | 0:1 1:1 | 12.9 | 21.3 |
| pdf | 1 | 100% | 0 | 0:1 | 3.5 | 3.5 |
| spa | 2 | 100% | 0 | 1:2 | 25.0 | 25.3 |
| static | 3 | 100% | 0 | 0:3 | 3.8 | 4.0 |
| all | 12 | 83% | 0 | 0:5 1:4 2:1 failed:2 | 23.0 | 204.4 |

## Per URL

| result | s | category | url | attempts (tier:verdict) |
|---|---|---|---|---|
| ok | 4.0 | static | https://example.com | 0:ok |
| ok | 3.8 | static | https://quotes.toscrape.com/ | 0:ok |
| ok | 2.8 | static | https://books.toscrape.com/ | 0:ok |
| ok | 24.6 | spa | https://quotes.toscrape.com/js/ | 0:incomplete 1:ok |
| ok | 25.3 | spa | https://www.scrapingcourse.com/javascript-rendering | 0:incomplete 1:ok |
| ok | 21.3 | lazy | https://quotes.toscrape.com/scroll | 0:incomplete 1:ok |
| ok | 4.6 | lazy | https://www.scrapingcourse.com/infinite-scrolling | 0:ok |
| failed | 287.4 | cf-challenge | https://www.scrapingcourse.com/cloudflare-challenge | 0:challenge 1:error 2:incomplete |
| failed | 204.4 | antibot | https://www.scrapingcourse.com/antibot-challenge | 0:challenge 1:error 2:incomplete |
| ok | 3.5 | pdf | https://pdfobject.com/pdf/sample.pdf | 0:ok |
| ok | 67.9 | big-site | https://www.reddit.com/r/TechSEO/ | 0:error 1:error 2:ok |
| ok | 54.7 | big-site | https://medium.com/ | 0:challenge 1:ok |
