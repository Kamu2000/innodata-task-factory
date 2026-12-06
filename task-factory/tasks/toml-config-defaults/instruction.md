# Add TOML config-file defaults with `click.toml_config_option`

Repository: pallets/click at the checked-out base commit. Work in the
repository root; the package source is under `src/click/`.

## Goal

Click can fill option defaults from a `default_map`, but there is no
built-in way to load that map from a config file. Add a pre-configured
option decorator, `click.toml_config_option`, that reads default
values for a command's options from a TOML file.

## Required behavior

1. A new function `toml_config_option` in `click/decorators.py`,
   exported as `click.toml_config_option`. It is used like
   `@click.option`:

   ```python
   @click.command()
   @click.toml_config_option()
   @click.option("--port", default=8000, type=int)
   def serve(port): ...
   ```

2. The decorator adds one eager, non-exposed option (default
   declaration `--config`; custom declarations such as
   `@click.toml_config_option("--settings")` must also work) whose
   value is the path of a TOML file. The path must exist and be a
   file (use `click.Path(exists=True, dir_okay=False)` semantics, so
   a missing file is the standard exit code 2 error mentioning that
   it does not exist).

3. When the option is given, the TOML file is loaded with the
   standard library `tomllib`. Values are taken from the table named
   after the command as invoked (e.g. `[serve]` for a command invoked
   as `serve`, including when it is a subcommand of a group), or from
   the table named by the decorator's `section=` keyword argument if
   one is given.

4. Each key in that table whose name matches one of the command's
   parameter names becomes that parameter's default (via the
   context's `default_map`). Keys that do not match a parameter are
   ignored. A missing table is not an error (defaults simply stay as
   declared). Values explicitly given on the command line override
   the file. TOML values flow through Click's normal default casting,
   so an integer in the file feeds an `int` option, `true` feeds a
   boolean flag, and a TOML array feeds a `multiple=True` option.

5. If the file cannot be parsed as TOML, invoking the command fails
   with exit code 2 and an error containing
   `Could not read TOML config file`. If the selected section exists
   but is not a table, that is an error as well.

6. When the option is not given, the command behaves exactly as if
   the decorator were absent.

## Non-goals / constraints

- Only TOML (via stdlib `tomllib`); no new dependencies, no other
  config formats.
- Do not change `default_map` handling in `Context` or `Parameter`;
  build on the existing mechanism.
- The decorator manages its own `callback`, `is_eager=True`, and
  `expose_value=False`; document that callers must not pass their own
  `callback`.
