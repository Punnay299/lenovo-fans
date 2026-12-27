# Lenovo fan tables from ACPI dumps: the fields of data.json

48 dumps of the ACPI tables of Lenovo laptops and handhelds. Every value was read from the disassembled firmware text by a script. Nothing in this file was measured.
What was measured on one laptop is on the page, in "Measured on one laptop". What the embedded controller does with a table is not visible in ACPI.

`null` means "not known", or, for `source_url`, that there is no public copy. An empty list means that the firmware has none.

**The whole file**
- `as_of`: the day of the data. `thermal_mode`: the tables are those of the "custom" mode (0xFF). The other modes are not listed.
- `totals`: for each combination, how many dumps have it and how many BIOS families they belong to. A dump whose BIOS version is not known counts as a family of its own.

**One entry in `dumps`**
- `bios_version`: as stated by the dump or its source.
- `bios_family`: the first four letters of the BIOS version. Dumps of one family can be from different versions or machines.
- `machine_name`, `machine_type`: the model and its four-character type, as the source gives them.
- `source`: "public dump", "own machine" or "sent by its owner". `source_url`: the page or file the dump came from. For four dumps from linuxhw/ACPI it is only the folder.
- `fan_method`: "yes" if both are true:
  1. the WMI method Fan_Get_Table (method 5 of LENOVO_FAN_METHOD) returns a table of levels, one for each point;
  2. the WMI data block LENOVO_FAN_TABLE_DATA has valid rows for the custom mode, which give the speed of each level.
- `fan_method_reason`: which case it is, in words.
- `fan_test`: "yes" if LENOVO_FAN_TEST_DATA gives a usable lowest and highest speed, and LENOVO_CAPABILITY_DATA_00 marks the speed of at least one of these fans as
  valid and settable. Usable: at most 25500 RPM, and still a range after rounding inwards to 100 RPM.
- `full_speed`: "yes" if entry 0x04020000 of LENOVO_CAPABILITY_DATA_00, the full speed switch, is marked valid, readable and writable.
- `tables`: the custom mode tables in the firmware. Often there are several, and the firmware picks one at run time, for example by the model variant.
  Which one a given machine uses is not in this file. The list is empty if there is no valid row.

**One entry in `tables`**
- `table`: a running number, in the order the script found them. It has no meaning in the firmware.
- `speeds`: for each fan, the speed of each level in RPM (FanTable_Data). The first value is level 1. The speeds of a fan do not always rise.
- `temperatures`: for each fan and sensor, the temperature of each point (SensorTable_Data), as the firmware stores it. The values look like degrees Celsius. 127 is the
  highest value seen, often for all the last points. What each sensor measures is not known.
- `fan_test_limits`: the lowest and highest speed of each fan in LENOVO_FAN_TEST_DATA, not rounded.
- `capability_data_00_fans`: the fans whose speed entry in LENOVO_CAPABILITY_DATA_00 is marked valid. It can differ from the fans in `speeds`.

**How a level, a speed and a point belong together.** A curve has one level for each point. Point N is reached at the Nth temperature. Its level L stands for the Lth
speed of the fan. The levels themselves can be changed at run time, so they are not in this file.

**How it was read.** The script finds the WMI blocks by their GUIDs and follows the assignments in the methods that return them. Where the result depends on a variable of
the firmware, it follows every case, and each different result is one table. Two tables can look the same here if they differ only in fields that are not listed.

**The other files**
- `fan-tables.txt`: the same tables as plain text.
- `check.py`: reads `index.html` back and checks that every value matches `data.json`, that no dump or table is missing, and that the measured speeds are those of their level: `python3 check.py`.
