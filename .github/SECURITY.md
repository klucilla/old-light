# Security

Old Light is a site made of files, with no accounts. On your device it keeps the language you chose and, on the page [Adopt an asteroid](https://oldlight.refute.science/adopt/), which asteroids you have looked at and any answer still waiting to be sent.

That page has the only server of the project, a [small program](../modules/asteroids/adopt-server/) at Cloudflare. It keeps which asteroid, yes or no, and the time. It does not keep a name, an e-mail or the address of your device. Like any place you visit online, Cloudflare sees that address while it answers you.

If you find a way to harm a visitor or the project, please don't open a public issue. [Report it in private](https://github.com/klucilla/old-light/security/advisories/new). You get an answer there.

Only the published site and the current `main` branch get fixes.
