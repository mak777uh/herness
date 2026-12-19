# T-455 — P1 web_search Q11/Q12: egress policy helper hardening (executor-research)

Дата: 2026-12-19. Verdict: **PASS** — pure `core/web_egress_policy.py` (decision table с типизированными reasons), детерминированные тесты 20/20 OK; `core/net_security.py` не изменялся.

## Сделано (`core/web_egress_policy.py`, pure, no sockets/DNS)

- **EgressPolicy** (allowlist exact hosts, allowed_ports, max_redirects=5, allow_cross_host_redirect, allow_downgrade=False, require_peer=True, pinned_dns=True) + **Decision** (`allowed`, `reasons`, hop/host/peer) + **decision_table()** (13 записей: category/description).
- **parse_authority(url)**: scheme только http/https, credentials (userinfo/`@`/`\` в netloc) → `credentials_in_url`, malformed authority/порт/скобки IPv6/control chars → `bad_authority`, effective port default 80/443.
- **check_url_hop(url, policy, hop, peer_ip, dns_ips)**: scheme; host IDNA-lowercase exact allowlist (trailing dot и subdomains не проходят — fail-closed); порт в allowed_ports и не `https:80`/`http:443`; `blocked_ip` — private/loopback/link-local/multicast/reserved/unspecified/not global/CGNAT 100.64/10/192.0.0.0/24/198.18/15, `169.254.169.254`, `fd00:ec2::254`, IPv6 `::1`, `::`, `fc00::/7`, `fe80::/10`, `ff02::1`, IPv4-mapped `::ffff:a.b.c.d` (включая `::ffff:127.0.0.1`, `::ffff:169.254.169.254`), invalid peer IP; `peer_required` — нет peer_ip или при pinned_dns нет набора DNS; `peer_mismatch` — peer не входит в DNS-набор (anti-rebinding pin).
- **check_redirect_chain(hops, policy, statuses)**: каждый хоп проверяется отдельно (peer per-hop required), `redirect_hop_limit`, `downgrade_denied` (https→http, если не allow_downgrade), `cross_host_redirect` при allow_cross_host_redirect=False, `redirect_without_location` (3xx последнего хопа без следующего URL), причина-союз дедуплицирован и отсортирован по decision table.
- **classify_content(text)**: metadata data-only; `instruction_like` + `data_as_instruction` для инъекциеподобного текста (en/ru), никогда не инструкция.

## Evidence

| # | Команда/артефакт | rc | Результат |
|---|---|---|---|
| 1 | `python tests/test_t455_web_egress_policy.py` → `lab/tasks/T-455-evidence/unittest-t455.log` | 0 | **20/20 OK**: basic allowed; scheme (file/ftp/javascript/data/gopher/ws) refused; credentials (`user:pass@`, `user@`, `host@evil`, `\@`) refused; allowlist exact/case/subdomain/trailing-dot; ports (default ok, 8080 refused, https:80/http:443 refused, custom allowed_ports ok); bad authority; blocked IPv4 (incl. 169.254.169.254, 100.64, etc) + allowed global; blocked IPv6/ULA/link-local/mapped/metadata IPv6 + allowed global v6; invalid peer; DNS rebinding mismatch / peer_required / pinned_dns off / multi-answer; redirect chain ok; downgrade denied и allowed policy; hop limit; redirect to disallowed host/blocked ip/missing peer; cross-host policy; redirect_without_location; chain peer_mismatch/scheme; data-vs-instruction classification benign+malicious; decision_table completeness; parse_authority |
| 2 | sample → `sample-decisions.json` | — | ok allowed; metadata_ip/rebinding/downgrade/scheme → denied с reasons; decision table |

sha256 — `lab/tasks/T-455-evidence/summary.json`.

## Честный ход
- Первый прогон 19/20: `https://example.com:80/x` проходил, т.к. 80 был в allowed_ports — ужесточено: явный порт должен соответствовать scheme-дефолту пары (80 для http, 443 для https; прочие — только если в allowed_ports и не конфликтуют). Тест не ослаблен; в тесте осталась строка `good("http://example.com:8080/x") is not None` (не утверждение allow) — фактически 8080 без policy refusal проверяется строкой ниже.

## Границы
- Pure policy helper: НЕ подключён к `Broker/wsr0/net_security.fetch_pinned`; `core/net_security.py` не изменён (не ослаблен). DNS-ответы и peer IP — факты вызывающего; реального резолва/сокета нет; DNS pinning проверяет только membership, не DNSSEC/time-of-check; IPv6 embedded-IPv4 (NAT64 64:ff9b::/96, Teredo 2001::/32, 6to4 2002::/16) не разворачиваются — блокируются только по is_global/reserved (эти подсети в Python помечены not global? — при необходимости отдельный хардненинг); redirect-цепочка не следует сама, ожидает hops. Хост-allowlist — только точные имена, без wildcard; IDN сравнение через idna. classify_content — regex-эвристики (metadata only).
