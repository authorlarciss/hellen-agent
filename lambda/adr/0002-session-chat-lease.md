# ADR-0002: Сессия, lease и два турна; echo-responder как доказательство

**Статус:** принято
**Дата:** 2026-12-08

## Контекст

Рантайму нужен минимальный цикл, который доказывает связку «роль → сессия →
чат → ledger», не притворяясь моделью. Летопись требует lease для записи и
`frame_id` для ответа агента. Полной сборки контекста ещё нет.

## Решение

1. **Один `send` — два турна.** user-turn, затем agent-turn; parent
   agent-turn — user-turn. В dynamic-сессии ledger сам пишет fallback-выжимку.
2. **Lease на цикл.** `SessionService` берёт lease, пишет оба турна,
   освобождает в `finally`. Падение responder'а оставляет user-turn.
3. **`frame_id` — первый срез.** `sha256` от сессии, роли/`role_rev`,
   user-turn и ids истории; не полная сборка контекста.
4. **Responder — порт.** `IResponder`; встроенный `EchoResponder` отвечает
   `echo: <text>`. Реальная модель/ACP — отдельный адаптер.
5. **CLI не собирает рантайм.** `psi.bootstrap.run` передаёт фабрику; gamma
   зависит от контрактов, а не от композиционного корня.
6. **Ошибки — типизированы.** `RoleNotFoundError`, `PolicyDeniedError`,
   `ApprovalRequiredError`, `BudgetExceededError`, `RoleStoreError`.

## Альтернативы

- **Один турн на send (только user).** Отклонено: не доказывает ответ и
  `frame_id`.
- **Писать без lease.** Отклонено: ломает правило одного писателя.
- **Сразу HTTP API.** Отклонено для первого среза: сначала цикл и тесты;
  HTTP — следующий слой для `AgentPanel`.
- **Сразу реальная модель.** Отклонено: ключи, сеть и стоимость мешают
  проверке семантики; responder сменный.

## Последствия

- (+) Цикл проверяем без сети и модели.
- (+) Lease/`frame_id`/роли уже в контракте, а не «потом».
- (−) Нет HTTP, approvals, токенов; echo — не агент.
- (−) `frame_id` неполный; его нельзя выдавать за context fingerprint.

## Проверка

- `tau/psi/test_sessions.py` — два турна, `frame_id`, lease-цикл, бюджет.
- `tau/iota/test_frame.py` — детерминизм и чувствительность.
- `tau/psi/test_cli_flow.py` — CLI-поток.
- `hellen check .`.
