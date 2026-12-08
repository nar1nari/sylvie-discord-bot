# Privacy Policy

This Privacy Policy explains what information the Sylvie Discord bot ("Sylvie", "the bot") and its website process, why, who receives it, and how you can have it deleted.

Sylvie is operated by **nar1nari (good_vibrations)** ("we", "us"), who is the controller of the data described here. Contact: **nar1nariq@proton.me**.

## 1. What the bot can see

Sylvie uses Discord's **Message Content** and **Server Members** privileged intents.

- **Message Content** lets the bot receive messages in channels it can access. It checks them for commands, for the words "Sylvie" or "Сильви", and for replies to its own messages.
- **Server Members** lets the bot look up members for birthday features and notice when someone leaves a server, so their birthday can be deleted.

Messages that do not trigger a command or an AI response may be held briefly in memory. They are not written to our database, and are sent to an AI provider only if someone replies to them in a way that triggers the AI (see section 3).

## 2. What we process and store

| Data | When | How long |
| --- | --- | --- |
| **Server settings:** server ID, birthday channel and notification setting, AI provider, model and API key, channel and role IDs allowed to use AI | When the server uses or configures these features | Until changed, or 7 days after the bot is removed from the server |
| **Birthdays:** server ID, user ID, day, month, optional year, date of the last greeting | When you use `/birthday set` | Until you use `/birthday remove`, you leave the server, or 7 days after the bot is removed |
| **AI memory:** short facts and the time they were saved | During AI conversations (see section 3) | Until removed with `/forget`, pushed out by newer facts (limit of 200 per server), or 7 days after the bot is removed |
| **AI conversation history:** recent messages, attachments and replies | During AI conversations | Held in memory only, up to 48 entries per channel. Cleared when the bot restarts or the server's AI model settings are changed or reset |
| **Music queue:** links, track details and who requested them | When you use music commands | Held in memory only, until played, removed, or playback ends |
| **Technical logs:** user and server IDs, server names, requested track links, error details | While the bot runs | Rotated automatically by size, so older entries are overwritten |
| **Website and API logs:** IP address, request time and address, browser information | When you visit the website or request its files | **7 days** |

**Birthdays are visible to others.** Members of the same server can see them with the birthday commands, and the confirmation of `/birthday set` is posted in the channel. If notifications are enabled, the bot posts a greeting that mentions you and, if you provided a year, shows your age.

## 3. AI features

AI features work only after a server administrator connects an AI provider using their own API key.

**When your message is sent to the AI provider.** If AI is configured and you are allowed to use it, your message is sent when you use `/ask`, write "Sylvie" or "Сильви" in a message, or reply to one of the bot's messages. You do not need to use a command.

**What is sent:**

- your message, its time, your display name and your user ID;
- attachments and their links (images, PDF and text files up to 8 MB; for other or larger files, the link only);
- if you reply to a message, **that message too**, with its author's display name and user ID and its attachments, even if the author is someone else;
- the recent AI conversation history of the channel;
- all memory facts saved for the server.

**Memory is shared across the whole server.** Sylvie decides on her own which facts to remember, for example a name or a lasting preference; you do not have to ask. Facts may include user IDs and information about people other than the one speaking. A fact learned in one channel, **including a private channel**, may be used in AI replies in any other channel of the same server and can be viewed with `/memory` by anyone allowed to use AI there.

Do not share sensitive or confidential information with Sylvie, or in messages that you expect others may send to her by replying.

**Providers.** The server administrator chooses one of: OpenAI, Anthropic, Google (Gemini), DeepSeek, Groq, or OpenRouter (which passes requests on to the model's own provider). The provider processes the data under its terms and privacy policy and the settings of the administrator's account, including its rules on retention and model training. Ask your server administrator which provider is used. We do not use message content to train AI models.

## 4. Why we process data

We process data only to run the features described above, keep the service secure, fix errors, and meet legal obligations. Where the GDPR or a similar law applies, our legal bases are:

- **performance of a contract:** providing the features you or your server ask for;
- **consent:** birthday data you choose to provide (you can withdraw it with `/birthday remove`);
- **legitimate interests:** AI replies and server memory in communities that enabled them, logging, security and abuse prevention;
- **legal obligation:** where the law requires us to keep or disclose data.

## 5. Who receives data

We do not sell personal data or use it for advertising. Data is received by:

- **Discord**, the platform the bot runs on;
- **the AI provider** chosen by the server administrator (section 3);
- **music sources:** the link you submit is requested from that source. Supported sources are Internet Archive, Jamendo, ccMixter, Freesound, Musopen, Newgrounds, SoundCloud, Bandcamp, hearthis.at, Mixcloud, and direct links to audio files or streams on other sites;
- **image services:** search tags you enter are sent to Safebooru or Rule34. The cat command requests an image from The Cat API without any information about you;
- **hosting providers** that run the service for us;
- **authorities**, when the law requires it.

## 6. Storage and security

Stored data is kept in a database on a server we control. AI API keys are encrypted in the database. Other database records, such as birthdays and memory facts, are not separately encrypted by the application. No system is completely secure.

Database backups are made before database updates, and the 10 most recent are kept. Deleted data can remain in these backups until they are replaced.

If a security incident affects your data, we will notify you and the relevant parties as required by law and Discord's rules.

## 7. Your choices and rights

You can:

- delete your birthday with `/birthday remove`;
- view server memory with `/memory`, if you are allowed to use AI;
- ask a moderator with the "Manage Messages" permission to remove facts with `/forget`;
- ask us to access, correct, export or delete your data, or to object to or restrict its processing.

To make a request, email **nar1nariq@proton.me** with your Discord user ID and, if relevant, the server ID. You do not need to post anything publicly. We may ask you to confirm that the account is yours. We respond within 30 days.

Server administrators can remove the AI connection with `/settings ai reset`. This does **not** delete memory facts. Removing the bot from the server deletes the server's data after 7 days.

If you are in the EEA, the UK, or another place with similar laws, you may also complain to your data protection authority.

## 8. Children

Sylvie is not intended for anyone below the minimum age required to use Discord in their country.

## 9. International transfers

Our servers, AI providers and other recipients may be located outside your country. Where the law requires it, we rely on appropriate safeguards for such transfers.

## 10. Changes

We may update this policy. The new version will be posted on this page with a new effective date.