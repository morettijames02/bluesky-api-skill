---
name: bluesky-api
description: Use the AT Protocol (Bluesky API) for account auth, profile lookup, feed retrieval, post/thread creation, and engagement actions. Use when a user wants to automate Bluesky actions (post, schedule-ready payloads, fetch timeline, reply, quote, like, repost) or needs implementation guidance for Bluesky integrations in scripts/apps.
---

# Bluesky API

Use this skill to implement reliable Bluesky automation with the official AT Protocol HTTP endpoints.

## Auth first

Use **app password** auth by default (not the main account password).

1. Create a session:

```bash
curl -sS https://bsky.social/xrpc/com.atproto.server.createSession \
  -H 'content-type: application/json' \
  -d '{"identifier":"HANDLE_OR_EMAIL","password":"APP_PASSWORD"}'
```

2. Extract:
- `accessJwt` (bearer for API calls)
- `did` (actor DID)

3. Refresh when needed:
- call `com.atproto.server.refreshSession` with `refreshJwt`.

## Core endpoints

Use these common XRPC endpoints:

- Login/session: `com.atproto.server.createSession`
- Get profile: `app.bsky.actor.getProfile`
- Author feed: `app.bsky.feed.getAuthorFeed`
- Home timeline: `app.bsky.feed.getTimeline`
- Search posts: `app.bsky.feed.searchPosts`
- Create post: `com.atproto.repo.createRecord`
- Delete post: `com.atproto.repo.deleteRecord`
- Like: `com.atproto.repo.createRecord` (collection `app.bsky.feed.like`)
- Repost: `com.atproto.repo.createRecord` (collection `app.bsky.feed.repost`)

Base URL is usually `https://bsky.social/xrpc/...`.

## Post creation pattern

Create posts by writing records to collection `app.bsky.feed.post`.

Required fields:
- `$type`: `app.bsky.feed.post`
- `text`
- `createdAt` (ISO timestamp)

Example:

```bash
curl -sS https://bsky.social/xrpc/com.atproto.repo.createRecord \
  -H "authorization: Bearer $BSKY_ACCESS_JWT" \
  -H 'content-type: application/json' \
  -d '{
    "repo":"'$BSKY_DID'",
    "collection":"app.bsky.feed.post",
    "record":{
      "$type":"app.bsky.feed.post",
      "text":"Hello from OpenClaw.",
      "createdAt":"'"$(date -u +%Y-%m-%dT%H:%M:%SZ)'"'"
    }
  }'
```

## Replies and quotes

For replies, include `reply` with parent/root strong refs.
For quote-post style behavior, include an `embed` referencing the target record URI/CID.

## Operational guardrails

- Never ask users for their main account password.
- Prefer env vars for secrets (`BLUESKY_IDENTIFIER`, `BLUESKY_APP_PASSWORD`).
- Add retry with backoff on 429/5xx.
- Keep idempotency in posting pipelines (store last post URI/CID).
- Validate text length and link formatting before publish.
- Enforce posting cooldown (e.g., 900s / 15 min) before each publish.

### Cooldown helper script

Use bundled script:

`python3 /data/workspace/skills/bluesky-api/scripts/post_with_cooldown.py --text "..." --min-interval-seconds 900`

Check-only mode:

`python3 /data/workspace/skills/bluesky-api/scripts/post_with_cooldown.py --check --min-interval-seconds 900`

State file default:

`/data/workspace/memory/bluesky-post-state.json`

## Practical workflow for content ops

1. Draft 3-10 post candidates.
2. Lint for tone, clarity, and CTA.
3. Publish via `createRecord` one-by-one.
4. Persist returned URI/CID.
5. Use URI/CID for replies, likes, repost flows.
6. Track engagement via feed/profile reads.

## If user asks for OAuth

Explain:
- Bluesky automation commonly uses app-password + session tokens.
- OAuth/client flows are possible but usually unnecessary for personal automation.
- Recommend app-password unless multi-user delegated auth is explicitly required.
