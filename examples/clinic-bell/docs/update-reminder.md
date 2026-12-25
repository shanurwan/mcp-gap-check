# Update a reminder

`PATCH /v2/reminders/{id}` changes a reminder that hasn't been sent.

| Field | Type | Description |
|---|---|---|
| `send_at` | string | New local time. |
| `message` | string | New text. |
| `pause_until` | string | Hold the reminder until this date. Only for reminders that already exist. |
