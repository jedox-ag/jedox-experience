# KPI cards on a percentage measure - the change in percentage points (Round G+J, 2026-12-03)

Every native KPI card whose measure is a percentage (the compiler gives it the format `"0.0%"` - A8: a measure named
`%` / percent / ratio / rate / share / margin %, its magnitude at most 2) shows its change against the comparison as
an **absolute difference in percentage points** - 31.2 % against 29.2 % is `+2.0 pp`, never the relative `▲ 6.8%`
the card computes itself ((31.2 - 29.2) / 29.2). Not opt-in: a correctness fix for every % card. A report without a
% card is built byte for byte as before; code: `scripts/wss_tk.py` (loaded only when a % card exists).

## What the build holds

| Where | What |
|---|---|
| KPI style | `comparisons[*].indicator.visibility.showVariance` = `false` - the card's own "variance in percentage" (KB *Canvas Native KPI*: "add a symbol and variance in percentage by using the Show symbol and Show Variance options") is off; `showSymbol` / `showIndicator` stay on: ▲ / ▼ and the better / worse colour have the same sign as the pp difference |
| KPIDATA | unchanged: `{PALO.VIEW.TABLEXML(...com1_viewxml),13,"0.0%"}` - every Jedox-saved card (the 15 reference reports, the 275 cards of jedox4beginners' "VisualVibe 275") uses 13; the code of the comparison type "Variance" is in no saved file, so it is not written |
| Parameter sheet | `rngKpiPctV<i>` / `rngKpiPctC<i>` = the bare `PALO.DATAC(rngDB,...)` of the card's primary / comparison coordinates (the coord of the KPI views: version / comparison filter, period / rngCmpPeriod, every filter and pin), `rngKpiPP<i>` = `(V - C) * 100` |
| comparison label | `<the label as before>&" "&IF(ROUND(pp,1)>0,"+",IF(ROUND(pp,1)<0,"−",""))&TEXT(ABS(pp),"0.0")&"pp"` - the card shows `▲   vs 29.2% Budget 2025 +2.0pp` (a real minus "−0.3pp"; import 2026-12-04: the earlier " · -0.3 pp" read as a double sign and wrapped "pp" onto a second line) |
| caption width | `kpi_cmp_names(..., pp=True)` measures the whole line as Jedox draws it (`wss_tk.pp_line_fits`: "vs 99.9% <version> <year> −9.9pp" in bold 13 px x 1.18, calibrated on two imports: 12-04 "Actual 2026" 176 px fitted, 12-07 "FC 3+9 2026" 180 px wrapped); a version that does not fit gets a short form for the % cards only (`rngKpiCmpNamePP`, `INFO % KPI cards: ...`), the other cards keep theirs; one that cannot fit even shortened takes the short year on the pp line only, "FC 3+9 ’26 −0.2pp" (`rngKpiYearTagS`, only for those versions). In a 240 px card Actual, Bud., Worst, Best and Strat. fit with the full year, FC 3+9 with the short year; a change of 10 pp or more may wrap |

## Import check (unproven until then)

- CONFIRMED 2026-12-04 (IndustrialDishwasher import): the relative % is off, ▲ / ▼ and its colour stay, the pp is right
  (38.6 % vs 38.9 % = -0.3). The line form was then changed to `<version> <year> −0.3pp` so it stays on one line.
- The % card shows `▲` / `▼` without a relative % and `vs <value> <version> <year> +x.xpp`; the pp equals the two
  values' difference x 100. If Jedox still prints the relative % (the type, not the indicator, draws it), save one card
  in Designer with the comparison type "Variance" and send it - its KPIDATA code then replaces 13 on % cards.
