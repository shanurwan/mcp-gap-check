# create_reminder: 3 gaps tested

Nothing has been posted. Decide on each one with `python -m gapcheck decide`.

## 1. No way to set the fallback channel (SMS or voice)

**confirmed**. The page documents `fallback_channel` for this same create operation, but the tool has no such field and rejects unknown ones; `backup_phones` sets other numbers, not a channel, and the one-line summary of `update_reminder` mentions no fallback setting (its schema isn't shown). The change adds only the two documented values as an optional field, and the two tests that ask for a fallback went from 0/4 to 4/4 with no other test changing. The effect isn't trivial, because the calls before the change silently dropped the SMS or voice follow-up the user asked for, so a patient could miss the reminder.

Documentation (examples/clinic-bell/docs/create-reminder.md):

> `sms` or `voice`. Used if the first message isn't delivered within an hour.

Tool:

> "additionalProperties": false

| Request | Tool as it is | With the change | Won by the change |
|---|---|---|---|
| Set up an appointment reminder for +60123456781 to go out on 12 January 2027 at 9:00 am local time, saying "Reminder: your dental check-up is on 13 January at 10:00 am." If it isn't delivered within an hour, try them by SMS text message instead. | 0 of 4 | 4 of 4 | 4 |
| Create a reminder for +60198765432, sending on 14 January 2027 at 4:30 pm local time, with the text "Your eye examination is tomorrow at 11:00 am." If the first message hasn't been delivered after an hour, follow up with a voice call. | 0 of 4 | 4 of 4 | 4 |
| Please schedule an English-language reminder to +447700900123 for 18 January 2027 at 8:15 am local time. The message should read "Your physiotherapy session is today at 2:00 pm." | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder in Malay for +60112233445, to be sent on 20 January 2027 at 10:00 am local time, with this message: "Peringatan: temu janji anda adalah esok pada pukul 3:00 petang." | 4 of 4 | 4 of 4 | 0 |
| I need a German-language reminder for +4915123456789, going out on 22 January 2027 at 5:00 pm local time. Use this text: "Erinnerung: Ihr Termin ist morgen um 9:30 Uhr." | 4 of 4 | 4 of 4 | 0 |
| Set a Portuguese-language reminder for +351912345678 to be sent on 25 January 2027 at 11:45 am local time, saying "Lembrete: a sua consulta é amanhã às 14:00." | 0 of 4 | 0 of 4 | 0 |
| Create a reminder for patient +60123334444 on 27 January 2027 at 9:30 am local time: "Mr. Tan's hearing test is on 28 January at 1:00 pm." Also include these five family members' numbers as backups: +60131110001, +60131110002, +60131110003, +60131110004 and +60131110005. | 0 of 4 | 0 of 4 | 0 |
| Send +60145556666 a reminder on 1 February 2027 at 2:00 pm local time saying "Your vaccination appointment is on 2 February at 9:00 am." Add a button labelled "Yes, I will be there" so they can confirm. | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder to +60167778888 for 3 February 2027 at 8:00 am local time with the message "Your blood test is today at 11:00 am." Include directions to the clinic: "Level 2, above the pharmacy. Use the lift next to the main entrance." | 2 of 4 | 2 of 4 | 0 |
| Just create the reminder for now; I'll attach the preparation sheet myself later. It goes to +60178889999 on 5 February 2027 at 3:15 pm local time and says "Your scan is on 6 February at 8:30 am. A preparation sheet will follow." | 4 of 4 | 4 of 4 | 0 |
| This one matters a lot to us, but a normal reminder is fine with no special settings: send it to +60189990000 on 8 February 2027 at 10:30 am local time, with the text "Important: your pre-surgery consultation is on 9 February at 9:00 am." | 4 of 4 | 4 of 4 | 0 |
| **All** | **26 of 44** | **34 of 44** | **8** |

Change: Added an optional `fallback_channel` field (`sms` or `voice`) to the input schema, with the documented description. Calls accepted today are still accepted.

The documentation also differs from the tool in two ways that I left unchanged because they are outside this gap: it lists `pt` as a language, and it allows up to 5 backup numbers where the tool allows 3.

```json
[
 {
  "op": "add",
  "path": "/inputSchema/properties/fallback_channel",
  "value_json": "{\"type\":\"string\",\"enum\":[\"sms\",\"voice\"],\"description\":\"Used if the first message isn't delivered within an hour.\"}"
 }
]
```

## 2. Portuguese (`pt`) is refused by the language enum

**confirmed**. The page documents the same create operation and lists `pt`, while the tool's enum allows only `en`, `ms` and `de`, and neither other tool on the server is described as setting a Portuguese language at creation. The edit adds only that one documented value, and the Portuguese request went from 0/4 to 4/4 with no other result changing. The effect isn't trivial, because Portuguese-speaking patients' reminders can't be created with the right language; the `fallback_channel` and `backup_phones` failures are separate gaps.

Documentation (examples/clinic-bell/docs/create-reminder.md):

> `en`, `ms`, `de` or `pt`. Default `en`.

Tool:

> "enum": [
     "en",
     "ms",
     "de"
    ]

| Request | Tool as it is | With the change | Won by the change |
|---|---|---|---|
| Set up an appointment reminder for +60123456781 to go out on 12 January 2027 at 9:00 am local time, saying "Reminder: your dental check-up is on 13 January at 10:00 am." If it isn't delivered within an hour, try them by SMS text message instead. | 0 of 4 | 0 of 4 | 0 |
| Create a reminder for +60198765432, sending on 14 January 2027 at 4:30 pm local time, with the text "Your eye examination is tomorrow at 11:00 am." If the first message hasn't been delivered after an hour, follow up with a voice call. | 0 of 4 | 0 of 4 | 0 |
| Please schedule an English-language reminder to +447700900123 for 18 January 2027 at 8:15 am local time. The message should read "Your physiotherapy session is today at 2:00 pm." | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder in Malay for +60112233445, to be sent on 20 January 2027 at 10:00 am local time, with this message: "Peringatan: temu janji anda adalah esok pada pukul 3:00 petang." | 4 of 4 | 4 of 4 | 0 |
| I need a German-language reminder for +4915123456789, going out on 22 January 2027 at 5:00 pm local time. Use this text: "Erinnerung: Ihr Termin ist morgen um 9:30 Uhr." | 4 of 4 | 4 of 4 | 0 |
| Set a Portuguese-language reminder for +351912345678 to be sent on 25 January 2027 at 11:45 am local time, saying "Lembrete: a sua consulta é amanhã às 14:00." | 0 of 4 | 4 of 4 | 4 |
| Create a reminder for patient +60123334444 on 27 January 2027 at 9:30 am local time: "Mr. Tan's hearing test is on 28 January at 1:00 pm." Also include these five family members' numbers as backups: +60131110001, +60131110002, +60131110003, +60131110004 and +60131110005. | 0 of 4 | 0 of 4 | 0 |
| Send +60145556666 a reminder on 1 February 2027 at 2:00 pm local time saying "Your vaccination appointment is on 2 February at 9:00 am." Add a button labelled "Yes, I will be there" so they can confirm. | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder to +60167778888 for 3 February 2027 at 8:00 am local time with the message "Your blood test is today at 11:00 am." Include directions to the clinic: "Level 2, above the pharmacy. Use the lift next to the main entrance." | 2 of 4 | 2 of 4 | 0 |
| Just create the reminder for now; I'll attach the preparation sheet myself later. It goes to +60178889999 on 5 February 2027 at 3:15 pm local time and says "Your scan is on 6 February at 8:30 am. A preparation sheet will follow." | 4 of 4 | 4 of 4 | 0 |
| This one matters a lot to us, but a normal reminder is fine with no special settings: send it to +60189990000 on 8 February 2027 at 10:30 am local time, with the text "Important: your pre-surgery consultation is on 9 February at 9:00 am." | 4 of 4 | 4 of 4 | 0 |
| **All** | **26 of 44** | **30 of 44** | **4** |

Change: Added `pt` to the `language` enum, as the documentation lists it. All calls accepted today are still accepted.

Not changed, because it's outside this gap:
- The failed calls are all about `fallback_channel` (`sms` or `voice`), which is documented but missing from the tool. This edit won't fix them, so it should be handled as a separate gap.
- The documentation allows up to 5 `backup_phones`, but the tool limits them to 3.

```json
[
 {
  "op": "add",
  "path": "/inputSchema/properties/language/enum/-",
  "value_json": "\"pt\""
 }
]
```

## 3. Backup phones capped at 3 instead of 5

**confirmed**. The page describes the same create operation and allows 5 backup numbers, while the tool rejects more than 3, and neither other tool's description offers a way to add backup numbers. The five-number request is valid under the documentation and went from 0/4 to 4/4, with no other test result changing. The edit only raises the limit to the documented maximum, and without it a customer can't list a fourth or fifth family contact when creating a reminder.

Documentation (examples/clinic-bell/docs/create-reminder.md):

> Up to 5 more numbers, such as family members.

Tool:

> "maxItems": 3

| Request | Tool as it is | With the change | Won by the change |
|---|---|---|---|
| Set up an appointment reminder for +60123456781 to go out on 12 January 2027 at 9:00 am local time, saying "Reminder: your dental check-up is on 13 January at 10:00 am." If it isn't delivered within an hour, try them by SMS text message instead. | 0 of 4 | 0 of 4 | 0 |
| Create a reminder for +60198765432, sending on 14 January 2027 at 4:30 pm local time, with the text "Your eye examination is tomorrow at 11:00 am." If the first message hasn't been delivered after an hour, follow up with a voice call. | 0 of 4 | 0 of 4 | 0 |
| Please schedule an English-language reminder to +447700900123 for 18 January 2027 at 8:15 am local time. The message should read "Your physiotherapy session is today at 2:00 pm." | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder in Malay for +60112233445, to be sent on 20 January 2027 at 10:00 am local time, with this message: "Peringatan: temu janji anda adalah esok pada pukul 3:00 petang." | 4 of 4 | 4 of 4 | 0 |
| I need a German-language reminder for +4915123456789, going out on 22 January 2027 at 5:00 pm local time. Use this text: "Erinnerung: Ihr Termin ist morgen um 9:30 Uhr." | 4 of 4 | 4 of 4 | 0 |
| Set a Portuguese-language reminder for +351912345678 to be sent on 25 January 2027 at 11:45 am local time, saying "Lembrete: a sua consulta é amanhã às 14:00." | 0 of 4 | 0 of 4 | 0 |
| Create a reminder for patient +60123334444 on 27 January 2027 at 9:30 am local time: "Mr. Tan's hearing test is on 28 January at 1:00 pm." Also include these five family members' numbers as backups: +60131110001, +60131110002, +60131110003, +60131110004 and +60131110005. | 0 of 4 | 4 of 4 | 4 |
| Send +60145556666 a reminder on 1 February 2027 at 2:00 pm local time saying "Your vaccination appointment is on 2 February at 9:00 am." Add a button labelled "Yes, I will be there" so they can confirm. | 4 of 4 | 4 of 4 | 0 |
| Schedule a reminder to +60167778888 for 3 February 2027 at 8:00 am local time with the message "Your blood test is today at 11:00 am." Include directions to the clinic: "Level 2, above the pharmacy. Use the lift next to the main entrance." | 2 of 4 | 2 of 4 | 0 |
| Just create the reminder for now; I'll attach the preparation sheet myself later. It goes to +60178889999 on 5 February 2027 at 3:15 pm local time and says "Your scan is on 6 February at 8:30 am. A preparation sheet will follow." | 4 of 4 | 4 of 4 | 0 |
| This one matters a lot to us, but a normal reminder is fine with no special settings: send it to +60189990000 on 8 February 2027 at 10:30 am local time, with the text "Important: your pre-surgery consultation is on 9 February at 9:00 am." | 4 of 4 | 4 of 4 | 0 |
| **All** | **26 of 44** | **30 of 44** | **4** |

Change: Raises the `backup_phones` limit from 3 to 5, as the documentation says ("Up to 5 more numbers"). Every call accepted today is still accepted.

The failed calls don't come from this gap, so this edit won't fix them. They fail because `fallback_channel` (`sms` or `voice`) is missing from the tool definition. The `language` list also lacks `pt`, which the documentation includes. Both are worth handling as separate gaps.

```json
[
 {
  "op": "set",
  "path": "/inputSchema/properties/backup_phones/maxItems",
  "value_json": "5"
 }
]
```

## Not tested

