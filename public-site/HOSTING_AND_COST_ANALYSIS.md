# Hosting, phone and chat: options and cost analysis

Prices were checked on vendor pricing pages on 2026-11-29. Items marked
*unverified* could not be confirmed from the vendor's own page and should be
checked before money is committed. Nothing in this document has been purchased.

## Recommendation in one paragraph

Host every landing page as one static site on **Cloudflare Pages** (free) under
the domain the group already owns, with each business on its own path. Run
support chat as the site's own widget backed by **Claude Haiku 5.5** through a
Cloudflare Pages Function (cents per month). Answer phones with a hosted voice
agent on **Retell AI** (about $13 per line per month at 100 minutes), starting
with one main line and adding per-business lines as call volume justifies them.
Expected total: **$0 to launch, about $15/month with one phone line, about
$67/month with five lines** at the volumes assumed below.

## 1. Website hosting

| Option | Free tier | Paid | Business use allowed | Notes |
|---|---|---|---|---|
| **Cloudflare Pages** (recommended) | 500 builds/month, 100 projects, 100 custom domains per project, 20,000 files per site | Functions beyond the free Workers quota: $5/month | Not stated on the pages checked (*unverified*; widely used commercially) | Deploys from a private GitHub repo. Free Workers quota is 100,000 requests/day, far above chat needs. Bandwidth limit not stated. |
| Netlify | 300 credits/month | $9/month Personal, $20/month Pro | Not addressed on pricing page | Credit-based metering makes cost harder to predict. |
| Vercel | Hobby: 100 GB transfer | Pro: $20 per seat per month | **Hobby is personal/non-commercial only** | Fine if the group is already on Pro for its apps; otherwise business pages on Hobby breach the terms. |
| GitHub Pages | Public repos only | n/a | **Not for running a business** per GitHub docs | Private-repo Pages needs a higher GitHub plan. Not suitable here. |
| Render static sites, Firebase Hosting, Hostinger | *unverified* | *unverified* | *unverified* | Not priced in this pass. A Hostinger preview runbook exists in the archive, so there may be an existing plan worth checking. |

**Domains.** The group's existing domain costs nothing extra: pages live at
paths such as `/social-content-pack`. A separate `.com` per brand is optional
at about **$11.81/year each** (Porkbun, renewal same price, WHOIS privacy
included). Cloudflare Registrar sells at cost; its price was not shown
(*unverified*).

## 2. Phone numbers with AI voice agents

| Option | Free credit | Number | Per minute | Build effort | Notes |
|---|---|---|---|---|---|
| **Retell AI** (recommended) | $10 | $2/month | $0.07–$0.31, typical sample $0.11, all-in | None: paste the prompt | No platform minimum. Simplest to run and to budget. |
| Vapi | $5 | 1 number included on free tier | $0.05 platform fee **plus** speech and model providers | Low | Total per-minute cost depends on providers chosen (*unverified*, usually similar to Retell). |
| ElevenLabs Agents | 15 minutes/month | Not listed | $6/month starter, $0.08/minute overage, telephony at cost | Low | Model fees billed separately. |
| Twilio + ConversationRelay (self-built) | none verified | $1.15/month | $0.0085 inbound + $0.07 relay = about $0.08, model billed separately | **High**: needs a custom always-on server | Cheapest per minute, but only worth it above roughly 1,000 minutes/month. |
| Telnyx (self-built) | not stated | about $1/month | $0.05 relay + carrier fees (*unverified*) | High | Similar trade-off to Twilio. |
| Bland | Start plan $0 | Included on Start | $0.14 | None | Next tier is $299/month. |
| Synthflow | none | quote only | quote only | None | No public pricing; excluded. |

**SMS is not included.** Texting from a US number needs 10DLC registration:
about $4 brand fee + $15 vetting once, then $1.50–$10/month per campaign.
The lines are set up for inbound voice only, so none of that applies.

**Compliance built into the agent scripts.** Each agent says it is an AI and
that the call may be transcribed, takes inbound calls only, never takes card
details, and takes a message instead of promising a callback time.

## 3. Website chat

| Option | Free tier | Paid | Notes |
|---|---|---|---|
| **Own widget + Claude Haiku 5.5** (built) | Works with no key as an FAQ bot | $0.10 per million input tokens, $0.50 per million output | About **$0.001 per conversation**. No vendor branding. Answers only from each business's verified facts. |
| Tawk.to | Free live chat with their branding; free AI tier with undisclosed limit | $29/month to remove branding; AI from $29/month | Good if a person will answer chats. |
| Crisp | Free: 2 operators, no AI | $45/month for AI | |
| Tidio | 50 conversations/month | from $33/month | Too small for the assumed volume. |
| Chatwoot (self-hosted) | Free software | Server cost (*unverified*) | Needs a server to maintain. |

## 4. Monthly cost scenarios

Assumptions: 100 call-minutes and 200 chat conversations per line per month.
Early volume will probably be lower, and phone cost scales down with it.

| Stage | What is running | Hosting | Chat | Phone | **Total / month** |
|---|---|---|---|---|---|
| 0. Launch | All pages live, chat in FAQ mode, no phone | $0 | $0 | $0 | **$0** |
| 1. AI chat on | Stage 0 + AI answers on every page | $0 | about $1–2 | $0 | **about $2** |
| 2. One main line | Stage 1 + one number answering for all businesses | $0 | about $2 | $2 + 100 × $0.11 = $13 | **about $15** |
| 3. Five lines | Stage 1 + a number per live business | $0 | about $2 | 5 × $13 = $65 | **about $67** |
| 3, light use | Same, 20 minutes per line | $0 | about $1 | 5 × ($2 + $2.20) = $21 | **about $22** |

Optional extras: separate brand domains at about $1/month each; Cloudflare
Workers paid plan $5/month only if free quotas are exceeded.

Retell's $10 sign-up credit covers roughly the first 90 minutes of calls.

## 5. What needs the owner

1. A Cloudflare account connected to the GitHub repo (see `DEPLOY.md`).
2. An Anthropic API key entered in Cloudflare as a secret, for AI chat.
3. A Retell (or Vapi) account with a card, then the numbers bought and the
   prompts in `voice/agents/` loaded (see `voice/README.md`).
4. Approval of the recurring spend: this is new spending outside the existing
   monthly cap in the operating decisions.
