# ADR-0008: Потоковый чат — SSE и `IStreamingResponder`

**Статус:** принято
**Дата:** 2026-12-08

## Контекст

Ответ модели может идти секундами; UI не должен ждать целиком. При этом
ledger пишет agent-turn только после завершения, а lease нельзя отпускать
между user и agent турнами.

## Решение

1. **`IStreamingResponder`** — необязательный порт:
   `stream(request) -> AsyncIterator[str]`.
2. **`SessionService.send_stream`** — единый путь:
   lease → user-turn → prompt/`frame_id` → `user` → `delta*` →
   agent-turn → `done` → release в `finally`.
3. **`send` собирает поток** в `ChatResult`; обычный HTTP не дублирует логику.
4. **SSE endpoint** `POST /messages/stream`: `text/event-stream`, события
   `{type: user|delta|done|error}`; ошибки — событием `error`, не HTTP-статусом
   после старта.
5. **Echo режет ответ** на куски; command/HTTP responders пока отдают один
   кусок — контракт уже потоковый, адаптеры догонят.
6. **UI-прокси не буферизует** SSE: читает и пишет чанки; браузер читает
   `ReadableStream` и обновляет пузырь.
7. **Lease до `done`.** Обрыв клиента закрывает генератор → `finally`
   release; user-turn остаётся фактом, agent-turn нет.

## Альтернативы

- **WebSocket.** Отклонено для среза: SSE проще, одно направление.
- **Ждать целиком и «анимировать».** Отклонено: не настоящий стриминг.
- **Писать agent-turn по кускам.** Отклонено: ledger — append-only турны,
  не токены; части ответа не факт.
- **Отдельный стриминговый responder для echo.** Отклонено: общий порт.

## Последствия

- (+) UI показывает ответ по мере поступления.
- (+) Один путь `send_stream` для SSE и обычного send.
- (+) Lease/аудит сохраняются.
- (−) HTTP/command responders пока один кусок; реальный SSE — следующий.
- (−) Нет backpressure/лимита на размер потока.
- (−) Обрыв клиента оставляет user-turn без agent-turn (факт, не транзакция).

## Проверка

- `tau/psi/test_stream.py` — события и история.
- `tau/gamma/test_stream_api.py` — API-события.
- `tau/gamma/test_http_server.py` — SSE endpoint.
- `hellen-ui/tau/gamma/test_server.py` — потоковый прокси.
- E2E UI → SSE → `echo: hello`.
- `hellen check .`.
