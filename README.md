# Lenovo laptop fan tables

Static reference page showing custom thermal mode (0xFF) fan tables read by a
script from disassembled ACPI dumps of Lenovo laptops and handhelds, and the fan
speeds measured on one of these laptops. Hosted at
https://punnay299.github.io/lenovo-fans/. This data is not from Lenovo and
covers only the dumps that could be found.

These tables are for reference. Do not write values to the firmware based on
this page: wrong values can stop the fans.

## Rebuild and check

```sh
python3 build.py
python3 check.py
```

Running `build.py` twice on the same `data.json` writes the exact same
`index.html`.

## Add a machine

Open an issue at https://github.com/Punnay299/lenovo-fans/issues with the
machine name, the BIOS version and the DSDT and SSDT tables.

**Do not upload a full acpidump, because its MSDM table can hold your Windows key.**

## Sources

14 dumps come from [linuxhw/ACPI](https://github.com/linuxhw/ACPI)
([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The others are
linked per machine on the page and in `data.json`.

## Licence

- This page, `data.json`, `fan-tables.txt`, `FIELDS.md`: CC BY-NC 4.0 ([LICENSE](LICENSE)).
- `build.py`, `check.py`: MIT ([LICENSE-MIT](LICENSE-MIT)).

© 2026 Punnay Sharma. Free to use and share with credit to Punnay Sharma and a link to this page. Commercial use needs a paid licence: [open an issue](https://github.com/Punnay299/lenovo-fans/issues).
