# Tests

Automated tests are not fully set up yet.

For now, use the built-in self-test command:

```powershell
python main.py
```

Then run:

```text
/selftest
```

You can also check Python syntax with:

```powershell
python -m py_compile main.py
```

Future tests should cover routing, memory file behavior, model selection, tool safety, and prompt construction.
