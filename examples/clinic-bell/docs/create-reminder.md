# Create a reminder

`POST /v2/reminders` creates one appointment reminder.

| Field | Type | Required | Description |
|---|---|---|---|
| `patient_phone` | string | yes | Phone number with country code. |
| `message` | string | yes | Up to 300 characters. |
| `send_at` | string | yes | Local time, for example `2027-03-01T09:00`. |
| `language` | string | no | `en`, `ms`, `de` or `pt`. Default `en`. |
| `fallback_channel` | string | no | `sms` or `voice`. Used if the first message isn't delivered within an hour. |
| `backup_phones` | array | no | Up to 5 more numbers, such as family members. |
| `confirm_button` | string | no | Text of a button that lets the patient confirm. Up to 20 characters. |
| `location_note` | string | no | How to find the clinic. |

## Attachments

Attachments such as a map or a preparation sheet are added after the reminder is created, with `POST /v2/reminders/{id}/attachments`.

## Removed fields

`priority` was removed in version 2. Requests that contain it are refused.
