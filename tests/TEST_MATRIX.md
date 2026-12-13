# Test Matrix (Phase 3)

## How to run
- Command: `python -m pytest -v`
- Isolated DB: per-test SQLite file via `tmp_path` fixture (`tests/conftest.py`), with dependency override + patched engine/session.
- Time control: `freezegun` for expiry/boundary/token-expiry tests.

## Required scenario coverage (TC01-TC20)

| ID | Scenario | Test | Type |
|---|---|---|---|
| TC01 | Olga, Nick, Mary, Nestor register | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC02 | All four log in and receive tokens | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC03 | Olga request without token rejected | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC04 | Olga creates Tech post with expiry | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC05 | Nick creates another Tech post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC06 | Mary creates another Tech post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC07 | Tech browsing returns 3 posts, no reactions/comments | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC08 | Nick and Olga like Mary's post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC09 | Nestor likes Nick's post and dislikes Mary's post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC10 | Counts: Mary 2 likes/1 dislike, Nick 1 like | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC11 | Mary cannot like her own post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC12 | Nick and Olga add >=2 comments each to Mary's post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC13 | Browsing returns correct counts and comments | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC14 | Nestor creates Health post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC15 | Health browsing returns appropriate post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC16 | Mary comments on Nestor's live Health post | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC17 | Mary's reaction after expiry rejected | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC18 | Expired Health post readable with existing comment | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC19 | Expired Sport browsing returns empty list | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |
| TC20 | Mary's post is most-active Tech post while Tech posts live | `tests/test_posts.py::test_tc01_to_tc20_full_scenario` | API integration |

## Additional required/edge coverage

| Area | Test | Type |
|---|---|---|
| Health/root smoke | `tests/test_health.py::test_health`, `test_root` | API integration |
| Duplicate registration | `tests/test_auth.py::test_register_duplicate_email` | API integration |
| Incorrect login / unknown user | `tests/test_auth.py::test_login_incorrect_password`, `test_login_unknown_user` | API integration |
| Invalid/expired token | `tests/test_auth.py::test_invalid_token_rejected`, `test_expired_token_rejected` | API integration |
| Invalid post input (missing/empty/invalid topic/naive/past expiry) | `tests/test_posts_extra.py::test_post_creation_validation` | API integration |
| Missing resource (post) | `tests/test_posts_extra.py::test_get_post_404` | API integration |
| Invalid status/topic filters | `tests/test_posts_extra.py::test_browse_filters_and_invalid_filters` | API integration |
| Repeated/swithed reaction + self-reaction + missing post + repeat-after-expiry | `tests/test_posts_extra.py::test_reaction_rules_and_edge_cases` | API integration |
| Empty comment / author can comment / multiple comments / comment after expiry | `tests/test_posts_extra.py::test_comment_rules` | API integration |
| Multi-topic post appears in both topics | `tests/test_posts_extra.py::test_browse_filters_and_invalid_filters` | API integration |
| Most-active empty result / invalid topic | `tests/test_posts_extra.py::test_most_active_empty_and_invalid_topic` | API integration |
| Expiry boundary before/at/after (API) | `tests/test_posts_extra.py::test_expiry_boundary_api` | API integration |
| Expiry boundary rule | `tests/test_unit_rules.py::test_post_status_boundary` | Unit |
| Reaction transition/repeat rule | `tests/test_unit_rules.py::test_reaction_switch_and_repeat` | Unit |
| Ranking tie-breakers (newest, then lowest id) | `tests/test_unit_rules.py::test_most_active_ranking_tie_breakers` | Unit |
| Data persists across app reopen (same DB file) | `tests/test_persistence.py::test_data_persists_across_app_reopen` | API/integration |

## Result (local run)
- Date: 2026-12-12
- Command: `python -m pytest -q`
- Result: `24 passed, 7 warnings in 8.81s` (warnings are dependency deprecations: httpx/starlette testclient, Pydantic class-based config, Starlette 422 constant name)

## Phase 5 manifest checks (no cluster required)

| Area | Test |
|---|---|
| Kustomization includes ConfigMap/PVC/Deployment/Service, excludes placeholder Secret | `tests/test_k8s_manifests.py::test_kustomization_resources_and_labels` |
| `DATABASE_URL` points at absolute PVC path (`/data/piazza.db`) and hides the JWT secret | `tests/test_k8s_manifests.py::test_configmap_uses_absolute_pvc_database_path` |
| 1 replica, `Recreate`, config/secret env refs, `/data` PVC mount, `/health` probes | `tests/test_k8s_manifests.py::test_deployment_single_replica_recreate_and_pvc` |
| Pod UID/GID 1000 matches the image user; container hardening | `tests/test_k8s_manifests.py::test_deployment_security_context_matches_image_uid` |
| Service is `LoadBalancer` on port 80 -> 8000 with the correct selector | `tests/test_k8s_manifests.py::test_service_is_load_balancer_on_port_80` |
| PVC is 1Gi `ReadWriteOnce` | `tests/test_k8s_manifests.py::test_pvc_is_single_writer_volume` |
| Example Secret contains only a placeholder and is not applied by kustomize | `tests/test_k8s_manifests.py::test_secret_example_is_placeholder_only` |

## Phase 5 result (local run)
- Date: 2026-12-12
- Command: `python -m pytest -q`
- Result: `31 passed, 1 warning in 7.71s`
- Manifest build: `kubectl kustomize k8s/` completed successfully.
- Smoke helper: `seed` + `verify` passed against a local server, and `verify` passed again after restarting the server against the same SQLite file (simulated Pod replacement).
- Container check: `docker build -t piazza-fastapi:phase5-local .` succeeded; the container ran as `uid=1000(appuser) gid=1000(appuser)`, reached `healthy`, and `verify` passed after deleting/recreating the container with the same named volume mounted at `/data`.
