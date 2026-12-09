<p>
  <a href="https://pruvyn.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
      <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.png">
      <img alt="Skills for mechanical engineers, by Pruvyn" src="assets/banner-light.png" width="900">
    </picture>
  </a>
</p>

# Skills for Mechanical Engineers

**By [Pruvyn](https://pruvyn.io)**, inspection software for machinery and plant engineering · [pruvyn.io](https://pruvyn.io)

Claude skills for the paperwork of building machines. Written by a quality manager with 15 years in turbomachinery.

Every machinery project drowns in documents that have to be checked against other documents: certificates against purchase orders, inspection plans against specifications, supplier documentation against what was ordered. The work is slow, it needs an expert, and the one deviation that matters is easy to read over on page 40.

These skills do that comparison work with Claude and show every step, so you can check the result instead of redoing it. They are free, open and small enough to adapt to your company's way of working.

## Installation

You need [Claude Code](https://code.claude.com/docs/en/overview) and [Python](https://www.python.org/downloads/) 3.10 or newer.

### Claude Code: one command

In a Claude Code session, type:

```text
/plugin install mech-eng-skills --marketplace pruvyn/mech-eng-skills
```

The skills load by themselves when a task fits. To update later: `/plugin marketplace update pruvyn`.

<details>
<summary><strong>Without the plugin system</strong> (copy the folder)</summary>

1. Click the green **Code** button on this page, then **Download ZIP**, and unzip it.
2. Copy the folder of the skill you want from `skills/` into your personal skills folder:

| System | Skills folder |
|---|---|
| Windows | `C:\Users\<your user name>\.claude\skills\` |
| macOS | `/Users/<your user name>/.claude/skills/` |

3. Restart Claude Code.

</details>

<details>
<summary><strong>Other agents</strong> (Cursor, Codex, Copilot and others)</summary>

```bash
npx skills@latest add pruvyn/mech-eng-skills
```

</details>

Then put your documents in a folder, open that folder in Claude Code and say what you need:

> Check certificate.pdf against the purchase order.

The first time, Claude sets up the Python packages it needs and asks before it runs anything.

## The skills

### material-certificate-check

Checks a material certificate (EN 10204 3.1 or 3.2, mill test certificate) against the purchase order and the material data sheet that came with it.

<p>
  <img alt="A certificate with six findings marked, next to the report that lists them" src="assets/material-certificate-check.png" width="900">
</p>

You order forged bars with a material data sheet attached. The certificate arrives with the delivery, and someone has to go through it line by line. The skill does that:

- **Chemical analysis** element by element, heat and product analysis.
- **Mechanical tests** including the test conditions. An impact test at the wrong temperature is a deviation, even if the energy passes.
- **Heat treatment, NDT, dimensions, marking** against the clauses of the order.
- **The certificate itself:** type, order number, heat number, declaration, inspection representative.

You get `report.xlsx` with every requirement, its source, what the certificate shows, the page and a status: `DEVIATION`, `NOT STATED`, `UNCLEAR`, `NOT VERIFIED` or `OK`. The same as text in `report.md`.

Try it on the [fictitious sample documents](examples/material-certificate-check/): an order with data sheet, a certificate with six planted findings (also as a poor scan) and a clean one with values exactly on the limits.

### Coming next

| Skill | What it will do |
|---|---|
| **Inspection test plan from the specification** | Read a project specification of hundreds of pages, collect every inspection and test requirement with its clause, and draft the ITP, or list what an existing ITP misses |
| **Deviation list for the bid** | Compare a customer specification with your own standard and list every point where you deviate, for the offer |
| **WPS and PQR check** | Check welding procedure specifications against their qualification records and the code |

Have a document check that costs you hours every week? [Open an issue](https://github.com/pruvyn/mech-eng-skills/issues) and describe it.

## How these skills stay honest

An AI that reads a certificate will happily tell you it looks fine. That is the failure these skills are built against.

- **No invented limits.** A requirement counts only if it is written in a document you supplied. If the order only names a standard, the report says so and marks the line `NOT VERIFIED` instead of filling in a value from memory.
- **Numbers are compared by a script,** exactly as printed. The language model reads the documents and decides what belongs together. It does not do the arithmetic.
- **Every finding has a source.** The clause of the order or data sheet it comes from, and the page of the certificate it was found on.
- **Unreadable stays unreadable.** A value that cannot be read with certainty is reported as `UNCLEAR`, not guessed.
- **No release.** The report says what was compared and what was found. Whether the material is accepted is your decision.

## Limits

- The check covers the documents you supply. What is written nowhere is not checked.
- Standards are not included, because their content is copyrighted. If your order only names a standard, add the relevant pages or the limits.
- Tested with English certificates, with decimal point and decimal comma. Tell me what breaks.

## About

Built by [Andreas Gawlowski](https://www.linkedin.com/in/gawlowski/): 15 years of quality management in turbomachinery, from the specification to the final inspection. Today he builds AI solutions and software for mechanical engineering companies. If your company has a process that eats time or still runs on Excel and email, [get in touch on LinkedIn](https://www.linkedin.com/in/gawlowski/).

These skills come from [**Pruvyn**](https://pruvyn.io), inspection software for machinery and plant engineering. Pruvyn runs test plans, technical inspections, deviations and the complete manufacturing record book in one workflow, instead of spreading them across Excel, inboxes and phone calls. Customers, suppliers and third-party inspectors work along by link. Developed in Switzerland. [Request a demo](https://pruvyn.io).

## License

[MIT](LICENSE). Use it, change it, build on it. The sample documents are fictitious: companies, numbers and values are invented.
