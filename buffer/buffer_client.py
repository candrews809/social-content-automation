"""Minimal Buffer GraphQL client (standard library only).

The API key is read from the environment variable named by BUFFER_KEY_ENV
(default BUFFER_API_KEY), so each brand can use its own Buffer account.
The key is never printed.
"""
import json
import os
import urllib.error
import urllib.request

API = "https://api.buffer.com/"

POST_FIELDS = "id status dueAt schedulingType channelId text error { message }"


def _key():
    name = os.environ.get("BUFFER_KEY_ENV", "BUFFER_API_KEY")
    key = os.environ.get(name)
    if not key:
        raise SystemExit(f"Missing Buffer key: set {name}")
    return key


def gql(query, variables=None, timeout=120):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {_key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"errors": [{"message": f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}"}]}


def list_posts(org_id, channel_ids, statuses, fields="id channelId status dueAt", max_pages=12):
    """Page through posts for the given channels and statuses."""
    rows, after = [], None
    for _ in range(max_pages):
        q = ("query($org: OrganizationId!, $ch: [ChannelId!], $after: String) {"
             " posts(first: 50, after: $after, input: {organizationId: $org,"
             f" filter: {{channelIds: $ch, status: [{', '.join(statuses)}]}}}})"
             f" {{ pageInfo {{ hasNextPage endCursor }} edges {{ node {{ {fields} }} }} }} }}")
        d = gql(q, {"org": org_id, "ch": channel_ids, "after": after})
        if "errors" in d:
            raise RuntimeError(json.dumps(d["errors"])[:600])
        page = d["data"]["posts"]
        rows += [e["node"] for e in page["edges"]]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    return rows


def create_post(post_input):
    q = ("mutation($input: CreatePostInput!) { createPost(input: $input) { __typename"
         f" ... on PostActionSuccess {{ post {{ {POST_FIELDS} }} }}"
         " ... on MutationError { message } } }")
    d = gql(q, {"input": post_input}, timeout=300)
    cp = (d.get("data") or {}).get("createPost")
    if not cp or cp.get("__typename") != "PostActionSuccess":
        raise RuntimeError(json.dumps(d)[:600])
    return cp["post"]


def read_post(post_id):
    d = gql(f"query($i: PostId!) {{ post(input: {{id: $i}}) {{ {POST_FIELDS} }} }}", {"i": post_id})
    if "errors" in d:
        raise RuntimeError(json.dumps(d["errors"])[:600])
    return d["data"]["post"]
