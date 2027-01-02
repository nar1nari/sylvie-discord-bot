# Sylvie

[![License: AGPL-3.0-or-later](https://img.shields.io/badge/license-AGPL--3.0--or--later-blue.svg)](LICENSE)

Sylvie is a feature-rich Discord bot with moderation, music, birthdays, AI chat,
fun commands, roleplay actions, and server configuration. It is fully localized
in English and Russian.

## Add Sylvie to your server

[**Invite Sylvie**](https://discord.com/oauth2/authorize?client_id=1276848855656435722&scope=bot%20applications.commands)

Use `/help` to browse every command available in your server.

## Features

- **AI chat** — talk to Sylvie with `/ask`; she remembers useful facts, and you
  can review or remove them with `/memory` and `/forget`. Server admins can
  configure the provider, model, API key, and who gets access, customize
  Sylvie's persona, appearance, preferences, and speech style with
  `/settings ai customize`, or reset AI settings with `/settings ai reset`.
- **Birthdays** — set your birthday, view upcoming birthdays, and let the bot
  post greeting notifications in a channel chosen by your server admins with
  `/settings birthday`.
- **Music** — play music in a voice channel with a queue, track skipping, and
  playback controls.
- **Fun & images** — flip a coin, meet the cat and dog commands, swim, and fetch
  images from Safebooru or Rule34.
- **Roleplay** — hug, kiss, bite, lick, pat, and sleep with GIFs served by the
  bot's API.
- **Moderation** — clear messages, kick, mute and unmute members, ban
  temporarily or permanently, unban users, and issue, review, or remove
  warnings with `/clear`, `/kick`, `/mute`, `/unmute`, `/ban`, `/unban`,
  `/warn`, `/warns`, and `/remwarn`. Durations accept values like `10m`,
  `2h30m`, or `7d`.
- **Configuration** — tailor features of the bot for your server with
  `/settings`: configure birthday notifications, the AI provider and model,
  access rules, and the system prompt.
- **Localization** — the bot is available in English and Russian.

## Report a bug

Found a bug or have an idea? [Open an issue!](https://github.com/nar1nari/sylvie-discord-bot/issues)

Please include what you did, what you expected, and what actually happened. A
screenshot or the error message helps a lot.

## Contributing translations

New locales are very welcome. All user-facing text lives in
[`src/sylvie/locales.yaml`](src/sylvie/locales.yaml), so adding a language does
not require changing any Python code.

1. Fork the repository and create a branch, for example
   `add-german-locale`.
2. Open `src/sylvie/locales.yaml`.
3. For every translation entry, add your locale code next to `en` and `ru`.
   Keep the existing structure and only add values:

   ```yaml
   commands:
     ping:
       name:
         en: ping
         ru: пинг
         de: ping
       description:
         en: Check the latency of my responses
         ru: Проверить задержку моих ответов
         de: Prüfe die Latenz meiner Antworten
   ```

4. Translate values only. Do not translate keys, and keep placeholders such as
   `{user}`, `{amount}`, and `{date}` exactly as they are.
5. Keep the YAML valid and UTF-8 encoded. Quote strings that contain special
   characters, `:` or leading punctuation.
6. Open a pull request describing the locale you added.

Do not edit generated or compiled files. If you are unsure about a term, leave
it in English rather than guessing — a partial but correct translation is much
easier to review.

## Forking Sylvie

You are free to fork this project and run your own bot. If you do, it would be
great if you kept a link to the original repository in your bot's description:

<https://github.com/nar1nari/sylvie-discord-bot>

## Self-hosting and development

Configuration, local development, API details, migrations, and Docker
deployment are documented in the [deployment guide](deploy/README.md).

## License

Licensed under the [GNU Affero General Public License v3.0 or later](LICENSE).

The free emojis used in the original bot are from [Icons8](https://icons8.com/).
