# The animation engine

This is the Go source of how the free characters of Muzoo move. `home.wasm` and `home.bin` in `custom_components/muzoo/www` are built from it. `home.bin` is the same program, packed with gzip.

## Build it

You need Go 1.27.5 and gzip. There are no outside Go packages.

```sh
./build.sh
```

With that version of Go, `home.wasm` comes out byte for byte the same as the published one. Another gzip can pack `home.bin` a little differently, but the program inside is the same.

## Good to know

- It only draws and moves. It gets no device names and opens no connections: the page around it, `stage.js`, loads the files and passes on what to show.
- `art` holds numbers: where each picture lies, how the parts fit together, and how the mouth moves with each sound. The pictures themselves are in `custom_components/muzoo/www`.
- "Zuzu" is the old working name.
- Plus is not here. You will still find its names in a few places, because the engine asks which character it has.

This source is here so you can read it, build it and check it. It is not open source: the [Muzoo Licence](../LICENSE) applies, so please don't copy it, sell it or make your own version of it.
