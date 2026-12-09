# What a certificate check covers

## The documents

A **material certificate** (EN 10204 type 3.1 or 3.2, also mill test certificate,
MTC, MTR, Abnahmeprüfzeugnis) is the manufacturer's record of the tests made on the
delivered material: chemical analysis, mechanical tests, heat treatment,
non-destructive tests, with a declaration that the delivery meets the order.

The **requirements** are in the purchase order. The order usually names the
material and a standard, lists extra requirements as numbered clauses, and attaches
or refers to a material data sheet or specification with tighter limits. The check
is against the order and what it refers to, in this priority: order text first,
then the attached data sheet or specification, then the named standard.

## Formal requirements

Add these to `requirements.json` for every check, group `formal` or
`identification`. Source: the order clause if there is one, otherwise "EN 10204"
or "order header".

| Requirement | What to look for in the certificate |
|---|---|
| Certificate type as ordered | "3.1" or "3.2" stated. A 2.2 test report is not a 3.1 certificate |
| Order number and item | Stated and identical to the order, character by character |
| Material designation | Grade, material number and delivery condition as ordered |
| Product, dimensions, quantity | As ordered |
| Heat number, traceability | A heat number is stated, it is the same on every page, and test results refer to it |
| Declaration of compliance with the order | A sentence that the delivery meets the order |
| Validation | Type 3.1: the manufacturer's authorized inspection representative, independent of the manufacturing department, named with function. Type 3.2: in addition the purchaser's representative or an inspector named by the regulations. A signature may be replaced by a statement that the document is valid without one |

## Where certificate checks go wrong

- **Heat analysis taken for product analysis.** Most certificates show only the heat
  analysis. If the order requires both, the product analysis is its own requirement.
- **Right value, wrong condition.** Impact energy at +20 °C instead of -20 °C,
  transverse instead of longitudinal, tensile test in a different heat treatment
  condition. The number passes, the test does not. Always compare the condition.
- **Average passes, single value fails.** Impact requirements usually limit both.
- **Limits from the wrong table.** Standards and data sheets give limits by
  thickness or diameter range and by delivery condition. Take the row that fits the
  ordered dimension, and name it in the source.
- **Tighter limits in the order.** A data sheet attached to the order overrides the
  standard. A certificate that "meets the standard" may still miss the order.
- **Units.** MPa and N/mm² are the same. ksi, ft·lbf, HRC and HBW are not converted
  here: record them as printed, the script flags the difference.
- **ppm and percent.** Hydrogen, nitrogen, boron are often in ppm; 0.0002 % is 2 ppm.
  Record the unit printed next to the value.
- **"max." values reported as "<".** `<0.005` meets a maximum of 0.010. Record
  `value` as the number and keep the sign in `as_printed`.
- **Decimal comma.** `0,023` is 0.023.
- **Similar identifiers.** Order numbers and heat numbers with swapped or missing
  digits are a common finding, and easy to read over.
- **Quality classes and acceptance levels.** For testing standards the number of a
  class does not tell you which is stricter. If the certificate states another
  class than ordered, it is a deviation (`text_match` `no`) unless the standard, as
  supplied, shows that the stated class includes the ordered one. If you believe
  from memory that the stated class is the stricter one, it is still `no`, with
  that belief in the note and `rests_on_memory` set: the user decides.
- **Standard editions.** If the order names an edition and the certificate another,
  record it as a text requirement that is not met, with a note.
- **Dashes in the certificate.** A dash or an empty cell means not determined. It is
  a finding only if the order requires that value. Hydrogen is measured on the
  liquid steel: it belongs to the heat analysis, and a dash for hydrogen in the
  product analysis is normal unless the order says otherwise. Do not record a dash
  as a value.
- **Product analysis with tolerances from a standard.** Data sheets often give
  limits for the heat analysis and refer to a standard for the permissible
  deviations of the product analysis. If that standard is not supplied, compare the
  product analysis with the heat analysis limits (`basis` `document`), say in the
  note and in `open_points` that the tolerances were not applied, and expect that a
  value slightly outside may still be acceptable.
- **Collective clauses.** "The certificate must state all results listed above" is
  not a requirement of its own: each missing result already is a finding. Do not
  count the same gap twice. One fact, one requirement: if a fact can fail two
  requirements (a test temperature that applies to the average and to the single
  values), keep both, and say in the hand-over that they are one issue.
- **Missing results.** A required test that does not appear is a finding, not a gap
  to skip: hardness, grain size, reduction ratio, a second tensile test per batch.
- **Several heats in one certificate.** Each heat must meet every limit on its own.
- **Carbon equivalent and other formulas.** If the order limits a calculated value
  and the certificate states it, check it like any value. If the certificate does
  not state it, compute it from the analysis, record it as a value with
  `"as_printed": "calculated"`, and say so in the note.
