# Add unambiguous prefix matching to `click.Choice`

Repository: pallets/click at the checked-out base commit. Work in the
repository root; the package source is under `src/click/`.

## Goal

Long choice lists (verbs like `start`/`stop`/`status`, resource
names, formats) force users to type full values. Add opt-in
**prefix matching** to `click.Choice`: a value that is an unambiguous
prefix of exactly one choice resolves to that choice.

## Required behavior

1. `click.Choice` gains a new constructor parameter
   `prefix_matching: bool = False`, stored as an attribute of the
   same name. Default behavior (exact matching only) is unchanged.

2. With `prefix_matching=True`, conversion works as follows:
   - An exact match against a choice always wins, even if the value
     is also a prefix of a longer choice (`"go"` with choices
     `["go", "gopher"]` converts to `"go"`).
   - Otherwise, if the (normalized) value is a prefix of exactly one
     choice's normalized form, conversion returns that choice (the
     original choice object, not the typed string).
   - If the value is a prefix of two or more choices, conversion
     fails with `BadParameter`. The error message contains the word
     `ambiguous` and lists the matching choices.
   - If the value is a prefix of no choice, conversion fails with the
     existing standard invalid-choice message
     (`'x' is not one of ...`).
   - The empty string never prefix-matches.

3. Prefix matching composes with the existing normalization rules:
   with `case_sensitive=False`, both the value and the choices are
   compared case-insensitively (`"APP"` resolves to `"Apple"` for
   choices `["Apple", "Banana"]`), and the returned value is the
   original choice. With `case_sensitive=True` (the default),
   prefixes are case-sensitive. Any `ctx.token_normalize_func`
   normalization applies the same way it does to exact matching.

4. End-to-end: an argument/option typed with such a `Choice` accepts
   unambiguous prefixes on the command line, and an ambiguous prefix
   produces the standard exit code 2 usage error containing
   `ambiguous`.

## Non-goals / constraints

- Shell completion behavior of `Choice` is unchanged.
- `Choice.get_invalid_choice_message` and the exact-match path are
  unchanged.
- No new dependencies.
