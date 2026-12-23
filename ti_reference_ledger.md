# Tweet Intelligence Reference Ledger (`ti_reference_ledger.md`)

**Policy:** Permanent, append-only Intelligence Layer ledger for `BharatOk/tweet-intelligence`.
- **Hard Ban on Summary Citations:** Every `ACTIVE` row MUST carry a verbatim quote extract pulled via `pull(budget=20000..30000)`, `read_source(ref=..., cursor=...)`, or `read_media(ref=...)`. Historical Loops 1–6 rows that only had `search`/`research` summaries without verbatim pulls are preserved in Part A with `Status: SUPERSEDED (summary-only pre-v4)` so nothing is lost while enforcing strict verbatim grounding on all `ACTIVE` rows.
- **Zero Silent Deletion:** Never delete rows; status-tag only (`ACTIVE` / `SUPERSEDED` / `REJECTED`).
- **Coverage-Axis Completion:** Each round sweeps unexplored axes (`pinned_playbooks`, `search(bookmarked_only=true)`, `whats_new`, `search(kind="linkedin"|"youtube"|"article"|"tweet", offset=...)`, `list_boxes` -> `@box:bN`, `related_content`, `read_media`).

---

## Part A — 1-Line Deduplication Index

| Ledger ID | Exact Ref ID | Kind | Author | Core Concept Tag | Status |
|---|---|---|---|---|---|
| `TI-L1-01` | `linkedin:7538632733795778561` | `linkedin` | `@outboundphd` (Eric Nowoslawski) | LinkedIn manifest preview blind-spot proof | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L1-02` | `linkedin:7536467353778417664` | `linkedin` | `@outboundphd` (Eric Nowoslawski) | LinkedIn Vision + full text hidden behind `[undescribed]` | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L1-03` | `youtube:oYQQH4NtpCc:en:True` | `youtube` | Mitchell Keller | Progressive-disclosure expert synthesis & recency decay | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L1-04` | `youtube:SHvozqgUpnU:en:False@box:b2` | `youtube_box` | Jordan Crawford | Topic-box multi-expert brief synthesis | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L1-05` | `tweet:2124907888367792309` | `tweet` | `@MitchellKeller_` | Deterministic SQLite state-machine gates (`watchlist=0`) | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L1-06` | `tweet:2111322832617480571` | `tweet` | `@coldemailchris` | Sample-first validation & deterministic fallback paths | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L3-01` | `tweet:2119819408461734319` | `tweet` | `@MitchellKeller_` | Lean agent loops over MCP + state snapshots | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L3-02` | `tweet:2109422880635093132` | `tweet` | `@MitchellKeller_` | Hill-climbing loops, wakeups & explicit state machines | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L3-03` | `youtube:cV_r1VZ5ivY:en:False@box:b3` | `youtube_box` | Mitchell Keller | Separate probabilistic judgment from deterministic code | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L3-04` | `tweet:2130118342988230771` | `tweet` | `@ENowoslawski` | Empirical tabular campaign scorecard (`Sends/Replies/Reply%`) | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L4-01` | `tweet:2108243839601475692` | `tweet` | `@MitchellKeller_` | Agent interfaces aligned with underlying state machine | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L5-01` | `tweet:2119817928480616923` | `tweet` | `@joshwhitfieldai` | Auditable scoring with per-criterion evidence citations | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L6-01` | `thread:2120268768215511283` | `thread` | `@coldemailchris` | Observed workflow execution time vs manual baseline | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L7-01` | `youtube:TkkKovtRNn8` | `youtube` | `@BlueprintGTM` (Jordan Crawford) | Theory -> Data -> Workflow; messy real-world data | `ACTIVE` |
| `TI-L7-02` | `youtube:7B2W0g2r5wo` | `youtube` | `@BlueprintGTM` (Jordan Crawford) | AI as organization mechanism; economic output per token | `ACTIVE` |
| `TI-L7-03` | `youtube:C7uMHESLZxo` | `youtube` | `@BlueprintGTM` (Jordan Crawford) | Proprietary dataset moat; near-zero marginal outcome cost | `ACTIVE` |
| `TI-L7-04` | `linkedin:7539071916851175424` | `linkedin` | `@outboundphd` (Eric Nowoslawski) | Anti-vibe-GTME failure audit ("dead presidents and silicon") | `ACTIVE` |
| `TI-L7-05` | `linkedin:7540053377955627008` | `linkedin` | `@outboundphd` (Eric Nowoslawski) | Manual-first validation before automating agents | `ACTIVE` |
| `TI-L7-06` | `article:2103559089154560000` | `article` | `@MitchellKeller_` | Bounded CLI/MCP tools, read-only verifier, zero cleanup debt | `ACTIVE` |
| `TI-L7-07` | `tweet:2131749138295357824` | `tweet` | `@MitchellKeller_` | T3 MCP remote orchestration with bounded host authority | `ACTIVE` |
| `TI-L7-08` | `tweet:2129999885214810242` | `tweet` | `@coldemailchris` | Terminal-first 1-source-of-truth context kills AI slop | `ACTIVE` |
| `TI-L7-09` | `tweet:2126328961135174138` | `tweet` | `@NickAbraham12` | Anti-vanity-theater operator ROI discipline | `ACTIVE` |
| `TI-L7-10` | `linkedin:7540803370304040961` | `linkedin` | `@nick-abraham` | Two-probe control-vs-payload fault isolation | `ACTIVE` |
| `TI-L7-11` | `tweet:2128528486134390940` | `tweet` | `@DeanFiacco` | Sample-first 95%+ self-checking QA & explicit removal ledger | `ACTIVE` |
| `TI-L7-12` | `tweet:2134967586010054736` | `tweet` | `@treg_ai` | Continuous multi-provider benchmarking & smart routing | `ACTIVE` |
| `TI-L7-13` | `tweet:2128862784943427957` | `tweet` | `@treg_ai` | Per-run tool cost/latency bill transparency | `ACTIVE` |
| `TI-L7-14` | `tweet:2128862795387097121` | `tweet` | `@treg_ai` | Run manually once, prove it works, then schedule | `ACTIVE` |
| `TI-L7-15` | `article:2132172672129748993` | `article` | `@coldemailchris` | 4-platform cold email deliverability proof baseline | `SUPERSEDED (summary-only pre-v4)` |
| `TI-L9-01` | `tweet:2132181678177063373` | `bookmark` | `@adamsalmanovbiz` | Outbound 2.0 real-time signal edge ("who to message rn") | `ACTIVE` |
| `TI-L9-02` | `tweet:2128964577123586542` | `bookmark` | `@alexwjones` | Messy CRM/account data causes costly downstream mistakes | `ACTIVE` |
| `TI-L9-03` | `linkedin:7538347119644954625` | `linkedin+media` | `@outboundphd` (Eric Nowoslawski) | Autonomous agent CLI execution + Vision contacts/reply chart | `ACTIVE` |
| `TI-L9-04` | `youtube:zmZi70uM668:en:True@box:b11` | `youtube_box` | Mitchell Keller | Building & running reliable end-to-end GTM signal systems | `ACTIVE` |
| `TI-L9-05` | `article:2123006121606562139` | `article` | `@seanlongden` | Anti-generic cold outreach; proof-first 2027 shift | `ACTIVE` |
| `TI-L9-06` | `tweet:2134377044238561781` | `tweet` | `@seanlongden` | Live funding/acquisition signal detection (`£22M` facility) | `ACTIVE` |
| `TI-L9-07` | `tweet:2123006121606562139#2@4ab0f391` | `related_hop` | `@seanlongden` | Proof-first research workflow (deep research -> concrete asset) | `ACTIVE` |
| `TI-L10-01` | `tweet:2102464856423284995` | `tweet` | `@coldemailchris` | Deliverability infra & permanent SMTP 5xx rejection | `ACTIVE` |
| `TI-L10-02` | `tweet:2129980475724767499` | `tweet` | `@DeanFiacco` | Pre-send domain/infra setup hygiene prevents blacklisting | `ACTIVE` |
| `TI-L10-03` | `youtube:gy9hUWJvYMQ:en:True@box:b13` | `youtube_box` | Cody Schneider | Data pipeline + warehouse + agent lockstep triad | `ACTIVE` |
| `TI-L10-04` | `linkedin:7536806967445499904` | `linkedin` | `@outboundphd` (Eric Nowoslawski) | Self-improving Claygent for off-database local business owners | `ACTIVE` |
| `TI-L10-05` | `tweet:2129730372061765841` | `related_hop` | `@andrehaykaljr` | Domain isolation & send-order protection | `ACTIVE` |
| `TI-L11-01` | `youtube:HW882ky-744:en:True@box:b10` | `youtube_box` | Reply | Inbox placement & domain health monitoring (GlockApps/Mailreach) | `ACTIVE` |
| `TI-L11-02` | `youtube:HW882ky-744:en:True@box:b16` | `youtube_box` | Reply | Structured email warmup & inbox filtering before outbound | `ACTIVE` |
| `TI-L11-03` | `youtube:gVtnCF3mmPE:en:True#4@62700` | `youtube` | Reply | 4-part pre-send deliverability checklist (domain, accounts, sequences, prospects) | `ACTIVE` |
| `TI-L11-04` | `tweet:2124920956376498319` | `tweet` | `@Shaursbtw` | Automated inbox rotation, warmup & sending-limit orchestration | `ACTIVE` |
| `TI-L15-01` | `tweet:2135310123694190920` | `tweet` | `@treg_ai` | Multi-platform live data aggregation (Amazon + LinkedIn + 4,400 data points) | `ACTIVE` |
| `TI-L15-02` | `youtube:yKImVaiPXzQ:en:True#4@84880` | `youtube` | `@outboundphd` (Eric Nowoslawski) | GTM leaders adopting terminal/CLI agent tools (Claude Code / Codex / Cursor) | `ACTIVE` |
| `TI-L16-01` | `tweet:2121268852994826355` | `tweet` | `@coldemailchris` | CLI/MCP Agent Outbound Shift (Ring 1-D) | `ACTIVE` |
| `TI-L16-02` | `youtube:xHLPeIW-iR0:en:True@box:b4` | `youtube_box` | `Jordan Crawford (Blueprint)` | Self-Healing Recovery & Subagent Context Discipline (Ring 2) | `ACTIVE` |

---

## Part B — Round-by-Round Verbatim Quote Extracts

### Loops 1–7 Migrated Verbatim Extracts (from `eric_jordan_room.md` & `eric_jordan_office.md`)

- **`TI-L1-01` (`linkedin:7538632733795778561`) & `TI-L1-02` (`linkedin:7536467353778417664`) — `@outboundphd`:** Pulled in Loop 1 (`pull(budget=6000)`) proving full untruncated LinkedIn case studies + Vision summaries existed in SQLite while `search()` hid them behind `[undescribed LinkedIn post, N words]`. Directly drove `EJ-1` deterministic ~220-rune preview + `[img:N vision]`.
- **`TI-L3-03` (`youtube:cV_r1VZ5ivY:en:False@box:b3`) — Mitchell Keller:** Pulled in Loop 3: separate probabilistic judgment from deterministic execution and feed structured failure logs back into the loop.
- **`TI-L3-04` (`tweet:2130118342988230771`) — `@ENowoslawski`:** Pulled in Loop 3 & Loop 7: empirical campaign scorecard table (`Sends / Replies / Reply % / Index / Positive`) proving real operator output over assertions.
- **`TI-L7-01` (`youtube:TkkKovtRNn8`) — Jordan Crawford (`@BlueprintGTM`):**
  > "you can't vibe code theory... Everything must be subservient to my concept of the theory... data in the real world is messy... progressive specific workflow"
- **`TI-L7-02` (`youtube:7B2W0g2r5wo`) — Jordan Crawford (`@BlueprintGTM`):**
  > "AI is the organization mechanism... economic output per token"
- **`TI-L7-03` (`youtube:C7uMHESLZxo`) — Jordan Crawford (`@BlueprintGTM`):**
  > "What is the marginal cost to provide an outcome? Unless you're sitting on a proprietary data set you're always fighting against the next evolution of compute"
- **`TI-L7-04` (`linkedin:7539071916851175424`) — Eric Nowoslawski (`@outboundphd`):**
  > "I just let it vibe gtme... this first round was a dumb use of dead presidents and silicon"
- **`TI-L7-05` (`linkedin:7540053377955627008`) — Eric Nowoslawski (`@outboundphd`):**
  > "you spend 3 weeks building an AI agent and then find out you can't even give away what it does for free... go do manually a couple of times and then build an agent to do it"
- **`TI-L7-06` (`article:2103559089154560000`) — Mitchell Keller (`@MitchellKeller_`):**
  > "freeze the brief, give agents bounded CLI and code-mode MCP tools, persist campaign state and decisions, stop at human approval gates, measure what happened, then turn a verified result into a reusable contract... Put judgment in skills, repeatable order in recipes and exact work in code... A faster agent run that leaves you with more cleanup is not a faster campaign... Keep the verifier read-only where possible"
- **`TI-L7-07` (`tweet:2131749138295357824`) — Mitchell Keller (`@MitchellKeller_`):**
  > "Setup t3 code... turn on t3 MCP... orchestrate all, and limit the use of its own computer"
- **`TI-L7-08` (`tweet:2129999885214810242`) — Christian Plascencia (`@coldemailchris`):**
  > "AI slop in cold email comes from a model that knows nothing about your market... GTM is moving into the terminal, with 1 source-of-truth doc every agent reads from. The part that takes longest is feeding it your context... That's why our GTM skill gets 90-95% right on the first pass"
- **`TI-L7-09` (`tweet:2126328961135174138`) — Nick Abraham (`@NickAbraham12`):**
  > "The best GTM engineer with the most intricate campaigns is useless if your offer sucks... Signals are cool but useless to 90% of companies right now. Fix offer + list first"
- **`TI-L7-10` (`linkedin:7540803370304040961`) — Nick Abraham (`@nick-abraham`):**
  > "Three things can happen:
  > - Both land in primary -> You're good to go.
  > - Both land in spam -> investigate your infrastructure.
  > - The first lands in primary and the second lands in spam -> make changes to copy."
- **`TI-L7-11` (`tweet:2128528486134390940`) — Dean Fiacco (`@DeanFiacco`):**
  > "checks its own work as it goes... Previews 100 real rows and flags what looks off, so you fix the filter on just 100 rows, not 10,000... Checks 50 random rows. If fewer than 95% are correct, it fixes the filter and runs again... Cleans the list... tells you what it removed and why... counts the leads, then stops"
- **`TI-L7-12` (`tweet:2134967586010054736`), `TI-L7-13` (`tweet:2128862784943427957`), `TI-L7-14` (`tweet:2128862795387097121`) — Treg (`@treg_ai`):**
  > "no single vendor is best at everything. So we continuously benchmark and route every task to the best provider for the price"; "An agent on a schedule spends money while you're not looking. treg shows each tool's price before the call, so every run ends with its bill... Run it once by hand. Hermes can keep what worked as a skill, then put it on its schedule"

### Loop 9 Net-New Coverage-Axis Extracts (2026-12-22 — Live `http://127.0.0.1:3011/mcp`)

**Coverage-Axis Sweep Receipt:**
- `pinned_playbooks`: `ARCHIVE_GAP` (`0 saved` playbooks).
- `search(bookmarked_only=true, query="cold email outbound signal clay deliverability", limit=10)`: 8 bookmarked rows -> pulled `TI-L9-01`, `TI-L9-02`.
- `whats_new()`: `32/212 items` (last 7 days) -> pulled `TI-L9-06`.
- `search(kind="linkedin", query="GTM outbound clay workflow automation", limit=8)`: 8 LinkedIn rows -> pulled `TI-L9-03` + `read_media`.
- `search(kind="youtube", query="outbound GTM research signal", limit=6)`: 6 YouTube rows including direct `@box:b11` -> pulled `TI-L9-04`.
- `search(kind="article", query="cold email playbook", limit=6)`: 6 X-article rows -> pulled `TI-L9-05`.
- `related_content(ref="article:2123006121606562139")`: 6 passages across 5 sources / 4 authors -> pulled `TI-L9-07`.
- **Pull Budget Receipt:** `pull(refs=[7 net-new refs], budget=24000)` -> `PULL | 7 refs | ~15925/24000 tokens`, `isError=false`.

- **`TI-L9-01` (`tweet:2132181678177063373`, Bookmark) — `@adamsalmanovbiz`:**
  > "F*CK it, outbound 2.0 is here
  > anyone can blast outreach. the edge is knowing who to message rn.
  > & i'm dropping the exact skill i built: to scrape the internet"
- **`TI-L9-02` (`tweet:2128964577123586542`, Bookmark) — `@alexwjones`:**
  > "We built a @Clay process for a $300M B2B SaaS company that closed them $7.5M ARR in the first 3 months.
  > Here's what we did:
  > They had a huge account list and messy company data in @Salesforce which led to a costly mistake."
- **`TI-L9-03` (`linkedin:7538347119644954625`, LinkedIn + `read_media` Vision) — Eric Nowoslawski (`@outboundphd`):**
  > "Some of the results from letting Grok Bot control the Clay cli and launch campaigns on my behalf last week split by offer and how many contacts we had to reach before we got a lead.
  > Remember, these numbers are all completely done with my Grok Bot and I don't touch anything about the set up except give it feedback once in awhile."
  > *`read_media` Vision Receipt (`#1 [image]`, `downloaded=true`):* "This dashboard titled 'Contacts by use case' displays a total of 4,690 contacts across 15 active use cases with lists and 8 use cases at zero. A horizontal bar chart breaks down various offer types alongside their respective 'contacts per positive response' metric, ranging from 8 for cash-pay medical pricing up to 620 for 24/7 trades receptionist."
- **`TI-L9-04` (`youtube:zmZi70uM668:en:True@box:b11`, YouTube Topic Box) — Mitchell Keller:**
  > "Topic Box [b11]: Builds a Jordan Crawford-style PVP outbound campaign in GTM Orchestrator that matches prospect ICPs to funded signal companies, deduplicates and enriches decision makers in bulk via AI Arc and DiscoLike 3x expansion, and pushes 618 leads (70% email hit rate) to Bison.
  > ...really guide you through the process of building reliable systems as well as running a reliable system."
- **`TI-L9-05` (`article:2123006121606562139`, X Article) — `@seanlongden`:**
  > "Most businesses send the same email to the same prospects with the same pitch.
  > 'We help companies like yours get more [result].'
  > Generic. Forgettable. Deleted.
  > Here's what we've been doing instead, and why I think this is going to become one of the biggest opportunities in cold outreach heading into 2027."
- **`TI-L9-06` (`tweet:2134377044238561781`, `whats_new`) — `@seanlongden`:**
  > "Here's a market I'd target to sell acquisition systems: companies buying OTHER businesses.
  > EverGrowth secured a £22M acquisition facility + publishes what it wants to buy.
  > The offer + emails I'd use to win them as a client and find owners open to selling:"
- **`TI-L9-07` (`tweet:2123006121606562139#2@4ab0f391`, `related_content` hop) — `@seanlongden`:**
  > "They buy proof. What This Looks Like in Practice Here's what we do at my lead gen agency: Step 1: Pull 50 companies we actually want to work with. Not spray and pray. Targeted.
  > Step 2: Use Grok bot to research each one in depth - their market, competitors, positioning gaps.
  > Step 3: Use Codex to help create for each one: GTM strategy Front-end offer built for cold traffic Landing page mockup Email copy they could actually use"

---

## Loop 10 Net-New Coverage-Axis Refs (Live `http://127.0.0.1:3011/mcp`, 2026-12-22)

- **`TI-L10-01` (`tweet:2102464856423284995`, `search(kind="tweet", offset=5)`) — `@coldemailchris`:**
  > "How We Mastered Cold Email Deliverability... (FULL COURSE) 10,000,000+ cold emails sent across 100+ B2B brands, producing 30,000+ leads and $70M+ in pipeline. None of it works if the message lands in spam. Deliverability is the layer everything else sits on.
  > Google moved from spam foldering non compliant bulk mail to rejecting it at the SMTP level in November 2025. Permanent 5xx errors, which means the message never lands anywhere."
- **`TI-L10-02` (`tweet:2129980475724767499`, `search(kind="tweet", offset=5)`) — `@DeanFiacco`:**
  > "You can get blacklisted before you send a single email
  > How you buy and set up your domains is what we see them watching the closest.
  > This is what's working for us right now..."
- **`TI-L10-03` (`youtube:gy9hUWJvYMQ:en:True@box:b13`, `search(kind="youtube", offset=5)` + `list_boxes`) — `Cody Schneider`:**
  > "Topic Box [b13]: Graph provides a 14-day trial offering data pipelines, a ClickHouse warehouse, Hermes agent infrastructure, and forward-deployed engineers to build bespoke marketing automations.
  > first off you need to have some type of data pipeline data warehouse and then also have uh some type of agent that's interacting with that information. Without all of those three together the agents are going to make really terrible decisions."
- **`TI-L10-04` (`linkedin:7536806967445499904`, `search(kind="linkedin", offset=5)`) — `Eric Nowoslawski (@outboundphd)`:**
  > "I used Sonnet 5.5 to self improve a Claygent to be the best it could be on finding local business owners. Here's what I did and how I can give it to you.
  > Most of the businesses in America don't show up in any B2B database.
  > Plumbers. Roofers. Florists. Salons. Auto shops. The owner isn't on professional social media, so the usual data providers come back empty."
- **`TI-L10-05` (`tweet:2129730372061765841`, `related_content` hop from `tweet:2102464856423284995`) — `@andrehaykaljr`:**
  > "put all your volume on one domain and google or outlook sends you straight to spam
  > here's every rule we use to send thousands of cold emails a day without burning domains
  > What's inside:
  > - the order that protects your domains"

---

## Loop 11 Net-New Coverage-Axis Refs (Live `http://127.0.0.1:3011/mcp`, 2026-12-22 — `pull(budget=12000)` `~4230/12000 tokens`)

- **`TI-L11-01` (`youtube:HW882ky-744:en:True@box:b10`, `youtube_box`) — `Reply`:**
  > "Specialized inbox placement platforms like GlockApps and Mailreach test outbound messaging across various email service providers to diagnose whether campaigns reach the primary inbox or get filtered into spam."
  > "that you can use to uh track your email health so there are a lot of tools and services that you can use to track your domain Health your campaigns and uh monitor your deliverability"
- **`TI-L11-02` (`youtube:HW882ky-744:en:True@box:b16`, `youtube_box`) — `Reply`:**
  > "New email accounts require structured warming through manual peer exchanges or automated networks like MailToaster with inbox filtering to establish sending history and protect domain reputation prior to outbound campaigns."
  > "there's really two times when warmup is going to be really important the first one being if you're using a brand new email address or new domain"
- **`TI-L11-03` (`youtube:gVtnCF3mmPE:en:True#4@62700`, `youtube`) — `Reply`:**
  > "[0:00-3:26] Hi. In this video, we'll go through the main things to check before you start sending. We have a deliverability checklist for this. It has four parts: your domain, your email accounts, your sequences, and your prospects."
  > "Next is warmup. If your domain is new or you haven't sent from it for a while, warm it up for at least two to three weeks before you start your sequences."
- **`TI-L11-04` (`tweet:2124920956376498319`, `tweet`) — `@Shaursbtw`:**
  > "Managing 1,000+ cold email inboxes is a nightmare. And the funny part? Sending emails isn't even the hard part. It's everything that comes with it."
  > "Imagine having a system that automatically rotates your inboxes, manages warmup cycles, and adjusts sending limits without your team having to touch every single inbox."
---

## Part B: Round 15 Appended Verbatim Extracts (Net-New Only — Live `http://127.0.0.1:3011/mcp`, 2026-12-22)

| Ledger ID | Discovery Tool + Query/Filter | Verbatim Tool Receipt (`pull` + Exact Short Verbatim Quote) | Mapped Deliverable Component & `EG-#` | Confidence |
|---|---|---|---|---|
| `TI-L15-01` | `whats_new(days=7)` -> `pull` (`tweet:2135310123694190920`) | `pull`: `"/last30days can now pull live amazon, linkedin data + 4,400 data points with Treg for free"` / `"Go rip it"` | Multi-Source Live Capture & Retrieval (`EG-1`, `EG-2`) | High |
| `TI-L15-02` | `related_content(ref="youtube:zmZi70uM668:en:True@box:b11")` -> `pull` (`youtube:yKImVaiPXzQ:en:True#4@84880`) | `pull`: `"If you are a goto market leader and you keep seeing people posting about cla code or codeex or cursor and you still keep thinking, I don't know what to do with this. I'm going to ignore it. I would really recommend you stop ignoring it and you you really got to start checking these tools out."` | Dual-Transport CLI/MCP GTM Agent Ergonomics (`EG-1`, `EG-7`) | High |
---

## Part B: Round 16 Appended Verbatim Extracts (Net-New Only — Live `http://127.0.0.1:3011/mcp`, 2026-12-23)

| Ledger ID | Discovery Tool + Query/Filter | Verbatim Tool Receipt (`pull(budget=20000)` + Exact Short Verbatim Quote) | Mapped Deliverable Component & `EG-#` | Confidence |
|---|---|---|---|---|
| `TI-L16-01` | `related_content(ref="youtube:yKImVaiPXzQ:en:True#4@84880", max_tokens=2000)` -> `pull(budget=20000)` (`tweet:2121268852994826355`) | `pull`: `"Claude Code hit $1B in annualized revenue within 6 months of launch... It was built for writing code, and my team has moved our ENTIRE outbound into it."` | Dual-Transport CLI/MCP GTM Agent Layer (`EG-1`, `EG-7`) | High |
| `TI-L16-02` | `search(kind="youtube", query="GTM agent pipeline recovery verification", offset=2)` -> `pull(budget=20000)` (`youtube:xHLPeIW-iR0:en:True@box:b4`) | `pull`: `"Topic Box [b4]: Claude Code and Opus 4.6 execute the pipeline plan, requiring context window management under fifty percent, self-healing error recovery, and subagent delegation to prevent context rot."` | Self-Healing Host Recovery & Subagent Verification (`EG-3`, `EG-5`, `EG-6`) | High |
