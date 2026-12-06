# Add command aliases to `click.Group`

Repository: pallets/click at the checked-out base commit. Work in the
repository root; the package source is under `src/click/`.

## Goal

Click groups currently require every subcommand to be invoked by its
exact registered name. Add **command aliases**: a command can be
registered under one canonical name plus additional alias names, and
invoking any alias behaves exactly like invoking the canonical name.

## Required behavior

1. `Group.add_command(cmd, name=None, aliases=None)` accepts an
   optional `aliases` iterable of strings. Each alias is registered
   for the command being added (whose canonical name is `name` or
   `cmd.name`).

2. `Group.command(...)` (the decorator) accepts an `aliases` keyword
   argument and forwards it to `add_command`. It must not be passed
   through to the `Command` constructor. Example that must work:

   ```python
   @click.group()
   def cli(): ...

   @cli.command(aliases=["srv", "s"])
   def serve(): ...
   ```

   Both `cli srv` and `cli s` run `serve`, as does `cli serve`.

3. Dispatch: `Group.get_command(ctx, name)` returns the registered
   command when `name` is the canonical name **or any of its aliases**,
   and `None` for unknown names. Arguments and options after an alias
   are parsed by the resolved command as usual. An unknown name that
   is merely similar to a command (e.g. `serv` for `serve`) still
   fails with the standard "No such command" error.

4. Help listing: the group's `--help` output lists each command
   **once**, under its canonical name (aliases do not create separate
   rows). For a command with aliases, its help row mentions them in
   the form `(aliases: srv, s)` (aliases in registration order,
   comma-separated) before the command's short help text. Invoking
   `<alias> --help` shows the resolved command's help.

5. Shell completion: when completing subcommand names for the group,
   aliases are offered as completion candidates alongside canonical
   names (prefix filtering applies to them the same way). Hidden
   commands' aliases are not offered.

6. Conflicts are registration errors: registering an alias that
   equals the command's own canonical name, an existing command name,
   or an alias already registered for another command raises
   `ValueError` from `add_command`.

## Non-goals / constraints

- Do not change the behavior of groups that register no aliases:
  `list_commands` consumers, help output, and completion for them
  must be byte-for-byte what they are today.
- Aliases are a `Group` feature; `CommandCollection` semantics are
  unchanged beyond inheriting `Group` behavior.
- No new dependencies. Keep the public API surface minimal: the two
  entry points above are the whole feature.
