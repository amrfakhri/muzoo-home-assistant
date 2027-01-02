# Muzoo

![Muzoo on a screen: a blue fluffy character looks worried and says that the front door is still open](https://raw.githubusercontent.com/amrfakhri/muzoo-home-assistant/main/docs/muzoo.jpg)

A little character for your smart home. It lives on the screens you already have, and tells you when a door is left open, a battery is low or the laundry is done.

For Home Assistant 2026.12 or newer. In English, German, Arabic, Spanish, French, Dutch, Italian and Polish.

[Website](https://www.lammahlabs.com/muzoo) · [Watch the setup](https://youtu.be/WVm902kID28) · [Help](https://www.lammahlabs.com/muzoo/help) · [What it connects to](https://www.lammahlabs.com/muzoo/connections)

## Install it

**The easy way**, without a GitHub account: [follow the steps on our website](https://www.lammahlabs.com/muzoo/get).

**Through the Marketplace**, if you prefer GitHub:

1. In Home Assistant, open **Settings**, then **Marketplace**.
2. Choose **Add from link** and paste `https://github.com/amrfakhri/muzoo-home-assistant`. Home Assistant asks you to connect a GitHub account, if you haven't yet.
3. Open **Muzoo** in the list and select **Install**. If Home Assistant asks for a restart, let it restart.
4. Open **Settings**, **Devices & services**, **Add integration** and choose **Muzoo**.
5. Open **Muzoo** in the sidebar and follow the four short steps.

Did you already install Muzoo from our website? Then you have the same version, and you don't need to change anything.

## Put it on a screen

Open Home Assistant on the screen you want, then open **Muzoo** there. The screen shows up in the list under **Screens**. Switch it on, and your character moves in.

It works on tablets, phones, computers, TVs with the Home Assistant app, Nest Hub and Chromecast, and on an Echo Show with TECHO5. The [help page](https://www.lammahlabs.com/muzoo/help) has the steps for each one.

## What is free

Four characters (an astronaut, Fluffy, a cat and a puppy) and alerts for doors, batteries, smoke, leaks, laundry, robots, rain, fresh air and the fridge. No account and no advertising.

Plus is optional. You pay once, and it adds eighteen more characters (among them Mira, a detective, a suit of armour and an old radio), voices, more wallpapers, games, reminders and a kids’ corner. The song there, “Hop Hop Hop”, is by Little Kino. You can [try it free for seven days](https://www.lammahlabs.com/muzoo/plus), without a card.

Muzoo does not replace a smoke or water alarm.

## Read the code

| Question | File |
|---|---|
| Which addresses does it use? | `const.py` and `plus.py` |
| What are the anonymous numbers, and when are they sent? | `tally.py`, and `_count` in `__init__.py` |
| How does it look for a new version? | `update.py` and `news.py` |
| What is sent for Plus? | `licence.py` |
| Which devices does it look at? | `discover.py` |
| What does the animation engine do? | the folder `engine` |

The Python files are in `custom_components/muzoo`. The folder `app` has the source of the small app that the easy way uses: it copies Muzoo into your Home Assistant and restarts it once.

The folder `engine` has the source of the animation engine and how to build it, so you can check all the code of the free version. Its built files are `home.wasm` and `home.bin` in `custom_components/muzoo/www`. What you don't find here: Plus with its kids’ corner, the add-on for the Echo Show, the phone app and our key service.

## Something is wrong, or you have an idea?

[Open an issue](https://github.com/amrfakhri/muzoo-home-assistant/issues) or write to hello@lammahlabs.com. In Muzoo, **Help** has a report you can copy. It holds no names from your home.

## Licence

Free to use in your own home, and you are welcome to read and check everything here. It is not open source: please don't copy it for others, sell it, or make your own version of it. The full text is in [LICENSE](LICENSE).

The letters are Baloo Bhaijaan 2 and IBM Plex Sans Arabic, both under the SIL Open Font License, and `wasm_exec.js` is from the Go project. Their licences are in the folder `licenses`.

Home Assistant is a project of the Open Home Foundation. Muzoo is not made or endorsed by them.
