# Add a `Duration` parameter type

Repository: pallets/click at the checked-out base commit. Work in the
repository root; the package source is under `src/click/`.

## Goal

Add a new parameter type, `click.Duration`, that parses human-friendly
duration strings such as `"1h30m"`, `"45s"`, and `"2d"` into
`datetime.timedelta` values, so CLIs can accept timeouts, intervals,
and delays without hand-rolled parsing.

## Required behavior

1. A new class `Duration` in `click/types.py`, subclassing
   `ParamType`, with `name = "duration"`, exported as
   `click.Duration` from the top-level `click` package (so
   `type=click.Duration()` works in `@click.option` / `@click.argument`
   and the help metavar shows `DURATION`).

2. Accepted string grammar: one or more `<number><unit>` components
   concatenated, optionally separated by whitespace. `number` is a
   non-negative integer or decimal (e.g. `1`, `1.5`). Units and their
   lengths:

   | unit | meaning      |
   |------|--------------|
   | `ms` | milliseconds |
   | `s`  | seconds      |
   | `m`  | minutes      |
   | `h`  | hours        |
   | `d`  | days         |
   | `w`  | weeks        |

   Examples that must parse: `"45s"` → 45 seconds; `"1h30m"` → 1 hour
   30 minutes; `"2d"` → 2 days; `"1w2d12h"`; `"500ms"` → 0.5 seconds;
   `"1.5h"` → 90 minutes; `"1h 30m"` (whitespace between components).

3. A string that is only a bare number (e.g. `"30"`, `"1.5"`) is a
   number of **seconds**. A bare number is only valid as the complete
   value: `"1h30"` is invalid.

4. Values that are already `datetime.timedelta` pass through
   unchanged; `int`/`float` values are interpreted as seconds.

5. Anything else is rejected with `BadParameter`. The error message
   must contain the phrase `is not a valid duration` and, for
   malformed strings, show the expected format including an example
   like `1h30m` and the unit list. Invalid examples: `""`, `"abc"`,
   `"1x"`, `"h30m"`, `"-5s"`, `"1h30"`, `"10y"`, `"1.2.3h"`.

6. The type must compose with normal Click machinery: option defaults
   given as strings (e.g. `default="30s"`) are converted, and invalid
   CLI input produces the standard exit code 2 usage error containing
   the message above.

## Non-goals / constraints

- No new dependencies; use only the standard library.
- Do not alter the behavior of any existing parameter type.
