# ADR-0003: HTTP рантайма для AgentPanel; POST только в runtime

**Статус:** принято
**Дата:** 2026-12-08

## Контекст

`AgentPanel` в `hellen-ui` — клиент рантайма, а не архива. UI-сервер уже
проксирует Агору (`/api/v1`, только GET). Чату нужен POST, но архив должен
остаться readonly. Нельзя смешивать «чтение архива» и «запись сессии».

## Решение

1. **Отдельный HTTP API рантайма** `/api/v1/agent/*`; порт 8767.
2. **`X-Agent-Api: 1`** — обязательный заголовок; без него 400.
3. **Маршруты:** `sessions` (GET/POST), `sessions/{id}/turns`,
   `sessions/{id}/messages` (POST), `roles`, `health`.
4. **UI проксирует только `/runtime/api/v1`** на рантайм; `/api/v1`
   остаётся Агорой и GET. POST вне `/runtime` — `405 readonly`.
5. **Ошибки — коды:** 403 policy, 404 session/role, 409 approval/budget,
   400 bad request.
6. **`AgentApi` зависит от `IAgentRuntime`**, а не от `AgentRuntime`;
   presentation не тянет композиционный корень.
7. **Loopback без auth** — первый срез; auth/rate-limit — следующий ADR.

## Альтернативы

- **POST в Агору.** Отклонено: архив readonly, запись — runtime.
- **Один общий прокси на оба бэкенда.** Отклонено: смешивает права и
  заголовки; `/runtime` делает границу явной.
- **WebSocket/SSE сразу.** Отклонено: S1-чат — request/response; стриминг
  добавим, когда появится реальный responder.
- **Auth сразу.** Отклонено для loopback-среза; риск принят локально.

## Последствия

- (+) AgentPanel работает без CORS и без доступа к Агоре на запись.
- (+) Граница «архив readonly / runtime пишет» видна в URL.
- (−) Два бэкенда и два заголовка; UI-сервер сложнее.
- (−) Нет auth/rate-limit; HTTP нельзя выставлять наружу.
- (−) `asyncio.run` на запрос — простота в ущерб throughput; для локального
  UI достаточно.

## Проверка

- `tau/gamma/test_http_api.py` — маршруты, send, ошибки.
- `tau/gamma/test_http_server.py` — заголовок, POST, 404.
- `hellen-ui/tau/gamma/test_server.py` — `/runtime` GET/POST, архив 405.
- E2E: UI-прокси → реальный runtime → `echo: hello`.
- `hellen check .`.
