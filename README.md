# Muzoo: the part that runs in Home Assistant

This is the code of [Muzoo](https://www.lammahlabs.com/muzoo) that can see your devices. It is here so you can read what it does before you install it.

Version 0.54.3.

- **integration/** is the Home Assistant integration. It finds your devices, decides when the pet says something, and talks to our addresses.
- **app/** is the source of the small Home Assistant app that copies Muzoo into your Home Assistant and restarts it once.

## Where to look

| Question | File |
|---|---|
| Which addresses does it use? | `integration/const.py` and `integration/plus.py` |
| What are the anonymous numbers, and when are they sent? | `integration/tally.py`, and `_count` in `integration/__init__.py` |
| How does it look for a new version? | `integration/update.py` |
| What is sent for Plus? | `integration/licence.py` |
| Which devices does it look at? | `integration/discover.py` |
| What may the app do? | `app/config.yaml` and `app/main.go` |

Every address is also explained in plain words here: https://www.lammahlabs.com/muzoo/connections

## Is this really what I have at home?

You can compare. After the install, the same files are in your own Home Assistant, in `custom_components/muzoo`. The files in `integration/` are copies of those, byte for byte, for the version named above.

## What is not here

The pets, pictures, sounds and animations, the pages that draw them on your screens, the add-on for the Echo Show, the phone app and our key service. So you cannot build Muzoo from this folder.

## Licence

This is not open source. You are welcome to read it and to check it. Please don't copy it, sell it, or make your own version of it. The full text is in [LICENSE.txt](LICENSE.txt).

Found a problem? Write to hello@lammahlabs.com.
