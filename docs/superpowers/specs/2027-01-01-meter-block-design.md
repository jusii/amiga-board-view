# The meter block

Owner, 1 January 2027: "I was thinking to reserve an area for onscreen multimeter readings, ie a block that is static or can be used to run a multimeter plugin", then "Yea start 1 with plugin slot" and, on the fault-finding techniques, "can we integrere too ?"

## Why
At the bench the meter is in one hand. The board already knows what many signals should read (`volts.ts`); the block puts the reading beside that, keeps it, and goes to the next pin.

## What it is
A block at the foot of the side panel in Repair mode, closed to one line until it is opened (or `M` is pressed). It never floats over the board. It works with any meter: type the reading, Enter saves it and goes to the next pin.

- Three kinds of reading: volts (power on), diode mode and resistance (power off). `OL` is a reading.
- Volts show the expected voltage and how far off the reading is. Where the board does not tell, it says so. It never says a part is faulty.
- Readings are per pin, in the project, and go in the `.abv` file as `readings`. Older viewers keep them unread.

## The techniques
- Rounds: a list of pins to measure in order. Supplies; this part's pins; this bus (D0, D1, ...). Worked out from the board's data, so no fault claims are needed.
- Odd one out: with four or more readings of one bus, on one part and of one kind, a reading that stands apart from the rest is marked. It is a comparison, not a verdict.
- Later: readings from a known good board beside yours, and a mark for a part that runs hot.
- Not here: what a reading means for a fault. That stays with the fault finder, which waits for a sourced knowledge base.

## Approaches
1. Built into the page, typed readings, plugins in files of their own (chosen: works offline and for everyone).
2. The whole block loaded on demand, as the chat is: nothing at the bench without a connection, and not in the offline file.
3. Live meters first: no meter to test with yet, and not every browser can reach one.

## The plugin slot (`web/src/meters.ts`)
A plugin has an id, a name, a line on how to connect it, `available()` and `connect(on, gone)`. It sends samples (kind, value, hold) and knows nothing of boards. The block shows the live value and says when it is steady; the person saves it. The list of meters stays hidden while there is no plugin.
