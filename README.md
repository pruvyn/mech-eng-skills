# Skills for mechanical engineering

[Claude skills](https://code.claude.com/docs/en/skills) for the paperwork of building machines: quality, inspection and documentation tasks that cost hours in every project and are mostly comparison work.

| Skill | What it does |
|---|---|
| [`material-cert-check`](skills/material-cert-check/) | Checks a material certificate (EN 10204 3.1, mill test certificate) against the purchase order and material data sheet, and lists every deviation with the place the requirement comes from |

## material-cert-check

You order forged bars with a material data sheet attached. The certificate arrives with the delivery. Someone has to go through it line by line: every element against its limit, the right test temperature, the right acceptance class, the right order number. This skill does that comparison and shows its work.

What it checks:

- **Chemical analysis** element by element, heat and product analysis.
- **Mechanical tests** including the test conditions: an impact test at the wrong temperature is a deviation even if the energy passes.
- **Heat treatment, non-destructive testing, dimensions, marking** against the clauses of the order.
- **The certificate itself:** type, order number, heat number, declaration, inspection representative.

What you get:

| File | What it is |
|---|---|
| `report.xlsx` | Every requirement with its source, what the certificate shows, the page, and the status |
| `report.md` | The same as text, findings first |
| `result.json` | For other software |

Five statuses: `DEVIATION`, `NOT STATED` (required, but not in the certificate), `UNCLEAR` (could not be read or decided), `NOT VERIFIED` (rests on a standard that was not supplied), `OK`.

How it stays honest:

- A limit counts only if it is written in a document you supplied. The skill does not fill in limits from memory without marking them.
- Numbers are compared by a script, exactly as printed, not by the language model.
- The report never says "accepted". It says what was compared and what was found. The decision is yours.

### Try it

[`examples/material-cert-check/`](examples/material-cert-check/) holds a fictitious order with material data sheet and two certificates: one with six deviations (also as a poor scan), one clean with values exactly on the limits. `expected-findings.md` lists what a correct check reports.

## Install

No programming is needed. You need [Claude Code](https://code.claude.com/docs/en/overview) (the desktop app or the terminal version) and [Python](https://www.python.org/downloads/) 3.10 or newer.

1. Click the green **Code** button on this page, then **Download ZIP**, and unzip it.
2. Copy the folder of the skill you want from `skills/` into your personal Claude skills folder:

| System | Skills folder |
|---|---|
| Windows | `C:\Users\<your user name>\.claude\skills\` |
| macOS | `/Users/<your user name>/.claude/skills/` |

3. Put your documents in a new folder, open that folder in Claude Code and ask, for example:

> Check certificate.pdf against the purchase order.

The skill loads by itself. The first time, Claude installs the Python packages it needs and asks your permission before running commands.

## Limits

- The check covers the requirements in the documents you supply. What is written nowhere is not checked.
- Standards are not included. If your order only names a standard, add the relevant pages or the limits.
- Tested with certificates in English with decimal point and decimal comma. Tell me what breaks.

## License

MIT. The sample documents are fictitious: companies, numbers and values are invented.
