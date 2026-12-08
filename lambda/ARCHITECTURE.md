# Архитектура hellen-agent

## Назначение

`hellen-agent` — рантайм: создаёт сессию с ролью/политикой, ведёт чат-цикл
и пишет турны в летопись. Он не является UI и не является летописью: роль
берётся из модели, факт — в ledger, клиент — снаружи.

Границы:

- модель (`hellen-axis`) хранит `kind=role`/`kind=policy`;
- летопись (`hellen-ledger`) хранит сессию/турны/lease;
- рантайм связывает их, но не импортирует внутренности;
- responder — сменный порт; первый — `EchoResponder`.

## Модули

| Модуль | Роль |
|---|---|
| `alpha` | DTO: `RoleSpec`, `PolicySpec`, `PolicyDecision`, `ChatRequest/Result`, ошибки |
| `beta` | правила: `RoleRepository`, `PolicyEngine`, `SessionService` |
| `delta` | порты `ISessionLog`/`IResponder`, адаптер `LedgerSessionLog`, echo, резолвер |
| `epsilon` | независимые сервисы (каркас) |
| `gamma` | CLI |
| `iota` | `frame_id` |
| `mu` | версия и контракты axis/ledger |
| `sigma` | журналирование |
| `zeta` | эксперименты (каркас) |
| `psi` | `AgentRuntime`, bootstrap, контракты |

## Роли и политики

`RoleRepository` дополняет схему модели осями из `ROLES.md` (не заменяет
пользовательские) и пишет `kind=role`:

`tool` (categorical multi), `model` (text), `max_depth` (measurable),
`interrupt` (categorical), `budget_turns`/`budget_tokens` (measurable),
`persona` (text, searchable), `cwd` (text), `role_version` (text),
`extends` (text).

`kind=policy`: `role` (text), `actor` (categorical), `allow`/`deny`
(categorical), `requires_approval` (categorical), те же бюджеты.

`PolicyEngine`:

- явный `deny` сильнее любого `allow`;
- нет правил — разрешено (`reason="no policy"`);
- бюджет — минимум из роли, политик и запроса;
- `requires_approval` поднимает `ApprovalRequiredError` (approval-flow —
  следующий срез).

## Сессия и чат

`SessionService.create_session`:

1. роль по `id`; нет — `RoleNotFoundError`;
2. policy-check; deny/approval — ошибка;
3. `Session(role=<address>, role_rev=<rev>, budget=decision.budget)`;
4. запись в ledger.

`send`:

1. сессия, роль из адреса (`Address.parse`, fallback — строка);
2. policy-check и проверка бюджета турнов;
3. lease на сессию;
4. user-turn (parent — последний турн);
5. `frame_id` из сессии, роли/ревизии, user-turn и истории;
6. responder;
7. agent-turn с `frame_id`, parent — user-turn;
8. release lease в `finally`.

Падение responder'а оставляет user-turn и освобождает lease — это факт,
а не транзакция. Полная компенсация/эффекты — долг ledger.

## `frame_id`

`sha256:` от канонического JSON: версия, сессия, роль, `role_rev`, id/текст
user-turn, ids истории. Это **не** полная сборка контекста: голова/окно/
эффекты и байт-стабильность — долг `hellen-ledger` ADR о `frame_id`.

## CLI

`role add|list`, `policy add`, `session create|list`, `chat`, `history`,
`serve`. CLI не собирает рантайм сам: `psi.bootstrap.run` передаёт фабрику,
поэтому `gamma` не импортирует `psi.bootstrap`.

## HTTP

`AgentApi` — над портом `IAgentRuntime`, без импорта `AgentRuntime`.
Маршруты:

- `GET /api/v1/agent/health`;
- `GET /api/v1/agent/sessions`;
- `POST /api/v1/agent/sessions` (`role`, `cwd`, optional project/mode/budgets);
- `GET /api/v1/agent/sessions/{id}/turns`;
- `POST /api/v1/agent/sessions/{id}/messages` (`{"text": "..."}`);
- `GET /api/v1/agent/roles`.

Заголовок `X-Agent-Api: 1` обязателен. Ошибки: 400 bad request, 403
policy_denied, 404 session/role_not_found, 409 approval_required/
budget_exceeded. `http_server` запускает `asyncio.run` на запрос; runtime не
держит loop-bound ресурсов. POST ограничен 1 МиБ; всё остальное — 405.
Сервер слушает loopback; auth/rate-limit — следующий слой.

## Дальше

- Auth/rate-limit для HTTP; сейчас loopback.
- Реальный responder (ACP/модель), approvals, бюджеты токенов.
- Сборка контекста/`frame_id` в ledger, привязки, выжимки диапазона.
