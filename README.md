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

**New:** [quality-graph](#quality-graph) links all quality records of an order into one graph you can ask questions, with an animated viewer.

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

### quality-graph

<p align="center">
  <img alt="Animated tour of the quality graph: documents are read, linked into a graph, then four questions are answered in their own views" src="examples/quality-graph/quality-graph-loop.gif" width="480">
</p>

Turns the quality records of an order into one graph you can ask questions.

The records of a machine are spread over dozens of documents: material certificates, heat treatment charts, weld maps, welder qualifications, NDT reports, dimensional reports, the calibration register, the as-built list, the NCR log, the ITP. Each one is checked on its own. The questions that matter run across them: "the forge blocked this heat, where did it go?" or "this impeller cracked in service, what else came out of the same furnace?" Answering them by hand takes days of searching through binders.

**How it works**

1. **Claude reads every page** and writes down every identifier with its page: certificate, heat, forging number, serial, weld, welder, furnace run, NDT report, instrument, NCR, hold point. Excel lists are read by a script. A coverage check makes sure no identifier on any page is skipped, and anything unreadable stays marked as unclear.
2. **Python links them into a graph.** Spellings like "H-4711", "Heat 4711" and "4711" are joined and listed. Nothing is linked by judgement.
3. **You ask in plain language.** Claude turns the question into a fixed query, the script computes the answer, and every line of the answer names its document and page.

**Questions it answers**

| Question | View in the viewer |
|---|---|
| The supplier blocked a heat. Which parts and which machines, shipped or still in the shop? | flow from heat to machine, lit hop by hop |
| A gauge failed calibration. Which measurements fall between the last pass and the failure? | time axis with the window shaded |
| A welder's qualification had expired. Which welds came after? | time axis |
| A part failed in the field. What does it share with other parts (heat, furnace run, inspector, supplier) and where are those parts now? | radial view around the failed part |
| Do the certificates cover every part that claims a heat? 3 forgings delivered, 4 parts claim them? | mass balance, the extra part falls outside |
| Do NCRs repeat at one supplier or for one cause? | bubble matrix supplier by cause |
| Show every record behind one part, with the warnings that come along. | evidence tree |
| What could not be linked, and what contradicts itself? An NDT report dated before its weld, a piece number outside its certificate, a part without a certificate. | loose ends |

**What you get**

- `graph.json`: the whole graph, every node and link with its source.
- `summary.md` and `loose_ends.md`: readable overview, open links and contradictions.
- `viewer.html`: one file, works offline, no server. One tab per question, each in its own animated view, "Play all" for a presentation. Hover any node to see document and page.

**Limits.** The graph can only link what is written on the documents: a dimensional report without an instrument number cannot be traced to the instrument, and the graph says so. Qualification dates, calibration history and which serial went into which machine usually live in lists, not in the record book, so bring those lists. A large record book takes time to read. The skill never releases or rejects anything: it lists what it found for the quality manager.

Try it on the [fictitious order](examples/quality-graph/): two centrifugal compressors, one shipped, one in the shop, 33 documents with nine planted findings. To see the result without running anything, download [`viewer.html`](examples/quality-graph/expected-output/viewer.html) from the example output and open it in your browser.

The idea of turning engineering documents into a graph you can question comes from Scott Duncan's open-source [P&ID to knowledge graph](https://github.com/scottduncanai/pid-to-knowledge-graph) skill for process plants. This skill does the same for quality records.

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
