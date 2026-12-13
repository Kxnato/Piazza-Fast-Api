#!/usr/bin/env python3
"""HTTP smoke test proving data survives a Kubernetes Pod replacement.

The script has two modes:

  seed    Register two users, log in, create a post, add a like and comments,
          then write the created IDs and credentials to a state file.
  verify  Re-read the same user, post, reaction counts and comments using the
          state file. Run it again after deleting the Pod (and again after a
          versioned image update) to prove the PVC-backed SQLite data survived.

Only the Python standard library is required, so it can be run from any
machine that can reach the LoadBalancer address.

Examples:
  python scripts/k8s_smoke_test.py health --base-url http://34.1.2.3
  python scripts/k8s_smoke_test.py seed   --base-url http://34.1.2.3
  python scripts/k8s_smoke_test.py verify --state-file k8s-smoke-state.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_STATE_FILE = "k8s-smoke-state.json"
TIMEOUT_SECONDS = 30


class SmokeTestError(RuntimeError):
    """Raised when an API response does not match the expected result."""


def api_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def request_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    token: str | None = None,
) -> Any:
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token is not None:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SmokeTestError(f"{method} {url} returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SmokeTestError(f"{method} {url} failed: {exc.reason}") from exc

    if not body:
        return None
    return json.loads(body.decode("utf-8"))


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise SmokeTestError(message)


def check_health(base_url: str) -> dict[str, Any]:
    health = request_json("GET", api_url(base_url, "/health"))
    expect(
        health.get("status") == "ok" and health.get("database") == "healthy",
        f"unexpected health response: {health}",
    )
    return health


def register(base_url: str, email: str, password: str) -> dict[str, Any]:
    return request_json(
        "POST",
        api_url(base_url, "/auth/register"),
        {"email": email, "password": password},
    )


def login(base_url: str, email: str, password: str) -> str:
    token = request_json(
        "POST",
        api_url(base_url, "/auth/login"),
        {"email": email, "password": password},
    )
    return token["access_token"]


def current_user(base_url: str, token: str) -> dict[str, Any]:
    return request_json("GET", api_url(base_url, "/auth/me"), token=token)


def create_post(base_url: str, token: str, title: str, body: str, topic: str) -> dict[str, Any]:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=120)
    return request_json(
        "POST",
        api_url(base_url, "/posts"),
        {
            "title": title,
            "body": body,
            "topics": [topic],
            "expires_at": expires_at.isoformat(),
        },
        token=token,
    )


def get_post(base_url: str, token: str, post_id: int) -> dict[str, Any]:
    return request_json("GET", api_url(base_url, f"/posts/{post_id}"), token=token)


def react(base_url: str, token: str, post_id: int, value: str) -> dict[str, Any]:
    return request_json(
        "PUT",
        api_url(base_url, f"/posts/{post_id}/reaction"),
        {"value": value},
        token=token,
    )


def comment(base_url: str, token: str, post_id: int, body: str) -> dict[str, Any]:
    return request_json(
        "POST",
        api_url(base_url, f"/posts/{post_id}/comments"),
        {"body": body},
        token=token,
    )


def write_state(path: Path, state: dict[str, Any]) -> None:
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def read_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SmokeTestError(f"state file not found: {path}. Run the 'seed' command first.")
    return json.loads(path.read_text(encoding="utf-8"))


def seed(args: argparse.Namespace) -> dict[str, Any]:
    base_url = args.base_url
    suffix = f"{int(time.time())}-{uuid.uuid4().hex[:8]}"
    password = f"Smoke-{uuid.uuid4().hex}"
    owner_email = f"k8s-smoke-owner-{suffix}@example.com"
    reactor_email = f"k8s-smoke-reactor-{suffix}@example.com"
    title = f"K8s persistence check {suffix}"
    body = "Created by scripts/k8s_smoke_test.py before the Pod replacement."

    check_health(base_url)
    owner = register(base_url, owner_email, password)
    reactor = register(base_url, reactor_email, password)
    owner_token = login(base_url, owner_email, password)
    reactor_token = login(base_url, reactor_email, password)
    expect(current_user(base_url, owner_token)["id"] == owner["id"], "owner login mismatch")
    expect(current_user(base_url, reactor_token)["id"] == reactor["id"], "reactor login mismatch")

    post = create_post(base_url, owner_token, title, body, args.topic)
    post_id = post["id"]
    react(base_url, reactor_token, post_id, "like")
    reactor_comment = comment(base_url, reactor_token, post_id, "Reactor comment before Pod replacement.")
    owner_comment = comment(base_url, owner_token, post_id, "Owner comment before Pod replacement.")

    final_post = get_post(base_url, owner_token, post_id)
    comment_bodies = {item["body"] for item in final_post["comments"]}

    expect(final_post["reactions"]["likes"] == 1, "expected exactly one like")
    expect(final_post["reactions"]["dislikes"] == 0, "expected no dislikes")
    expect(len(final_post["comments"]) == 2, "expected two comments")
    expect(reactor_comment["body"] in comment_bodies, "reactor comment missing")
    expect(owner_comment["body"] in comment_bodies, "owner comment missing")

    state = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "post_id": post_id,
        "topic": args.topic,
        "title": title,
        "body": body,
        "owner": {"id": owner["id"], "email": owner_email, "password": password},
        "reactor": {"id": reactor["id"], "email": reactor_email, "password": password},
        "expected": {
            "likes": 1,
            "dislikes": 0,
            "comment_bodies": sorted([reactor_comment["body"], owner_comment["body"]]),
            "status": "Live",
        },
    }

    state_path = Path(args.state_file)
    write_state(state_path, state)
    return {
        "ok": True,
        "mode": "seed",
        "post_id": post_id,
        "state_file": str(state_path.resolve()),
        "health": check_health(base_url),
        "post": {
            "id": final_post["id"],
            "title": final_post["title"],
            "status": final_post["status"],
            "reactions": final_post["reactions"],
            "comment_bodies": sorted(comment_bodies),
        },
    }


def verify(args: argparse.Namespace) -> dict[str, Any]:
    state_path = Path(args.state_file)
    state = read_state(state_path)
    base_url = args.base_url or state["base_url"]
    post_id = state["post_id"]
    expected = state["expected"]

    check_health(base_url)

    owner_token = login(base_url, state["owner"]["email"], state["owner"]["password"])
    reactor_token = login(base_url, state["reactor"]["email"], state["reactor"]["password"])
    owner_id = current_user(base_url, owner_token)["id"]
    reactor_id = current_user(base_url, reactor_token)["id"]

    expect(owner_id == state["owner"]["id"], "owner user did not persist")
    expect(reactor_id == state["reactor"]["id"], "reactor user did not persist")

    post = get_post(base_url, owner_token, post_id)
    comment_bodies = sorted(item["body"] for item in post["comments"])

    expect(post["id"] == post_id, "post id mismatch")
    expect(post["author_id"] == state["owner"]["id"], "post author mismatch")
    expect(post["title"] == state["title"], "post title mismatch")
    expect(post["body"] == state["body"], "post body mismatch")
    expect(post["topics"] == [state["topic"]], "post topics mismatch")
    expect(post["status"] == expected["status"], f"post status is {post['status']!r}")
    expect(post["reactions"]["likes"] == expected["likes"], "like count did not persist")
    expect(post["reactions"]["dislikes"] == expected["dislikes"], "dislike count did not persist")
    expect(comment_bodies == expected["comment_bodies"], "comments did not persist")

    # The reactor must still be able to read the post after re-login.
    reactor_view = get_post(base_url, reactor_token, post_id)
    expect(reactor_view["id"] == post_id, "reactor could not read the persisted post")

    return {
        "ok": True,
        "mode": "verify",
        "base_url": base_url,
        "post_id": post_id,
        "status": post["status"],
        "reactions": post["reactions"],
        "comment_bodies": comment_bodies,
        "owner_id": owner_id,
        "reactor_id": reactor_id,
    }


def health(args: argparse.Namespace) -> dict[str, Any]:
    return {"ok": True, "mode": "health", "base_url": args.base_url, "health": check_health(args.base_url)}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)

    health_parser = subparsers.add_parser("health", help="Check /health on the deployed API")
    health_parser.add_argument("--base-url", required=True)
    health_parser.set_defaults(func=health)

    seed_parser = subparsers.add_parser("seed", help="Create users, a post, a like and comments")
    seed_parser.add_argument("--base-url", required=True)
    seed_parser.add_argument("--state-file", default=DEFAULT_STATE_FILE)
    seed_parser.add_argument("--topic", default="Tech")
    seed_parser.set_defaults(func=seed)

    verify_parser = subparsers.add_parser("verify", help="Verify seeded data still exists")
    verify_parser.add_argument("--state-file", default=DEFAULT_STATE_FILE)
    verify_parser.add_argument(
        "--base-url",
        default=None,
        help="Override the base URL stored by the seed command",
    )
    verify_parser.set_defaults(func=verify)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        result = args.func(args)
    except SmokeTestError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
