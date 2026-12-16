# Jedox Global UI/UX and Reporting Standard (transcript)

Source: `Jedox_GlobalJX_Reporting Standard_Recommendation.docx`, the default design standard for consultants, product managers, solution advisory, implementation teams and partners. It was transcribed on 2026-11-07 with its tables kept as written. The images it contains are in `assets/screenshots/standard-*.png`.

Where the user has decided differently (2026-11-07), the **Design tokens** table in SKILL.md wins. This file records what the standard says. It is not the final decision.

Overall intent: use Jedox branding as the base, but clarity always comes first. A user should understand the screen quickly, see what matters, and trust the numbers without needing an explanation.

## 1. Design principles

| Principle | Meaning |
|---|---|
| Clarity | The screen makes sense within a few seconds. Remove anything that does not help a decision |
| Consistency | Same colours, fonts, layouts, filters and behaviour across the whole solution |
| Decision focus | Start with the business question, then choose the KPIs, charts and tables that answer it |
| Trust | Numbers reconcile, update when users change filters or inputs, and use clear business labels |

## 2. Typography

The preferred font is Segoe UI. Inter or Calibri can be used when needed, and Arial is the fallback. Use no more than two fonts in one solution. The standard asks for sentence case; the user overrode this, see SKILL.md.

| Use | Size | Rule |
|---|---|---|
| KPI value | 32 pt | Largest text on the screen; headline values only |
| Section title | 20 pt | Main areas on a page |
| Chart title | 15 pt | Short, business focused |
| Label | 13 pt | Filters, labels, card headings |
| Table text | 12 pt | Reports and planning tables |

**KPI card properties**, from the Canvas KPI property panel shown in the standard (`standard-kpi-card-properties.png`):

| Property | Value |
|---|---|
| Background | `#F0EFE7` (the user chose white instead) |
| Radius | 16 on all corners |
| Width | 310 |
| Padding | Medium |
| Margin | None |
| Title | Medium, `#6E7881` |
| Value | Semi Bold, `#212B36` |
| Comparison | Medium, `#6E7881` |

## 3. Colours

Use Jedox colours as the base. For business status use the colours people already understand: green positive, red negative, amber attention. Do not replace business meaning with brand colour.

| Colour | Hex | Where |
|---|---|---|
| Jedox navy | `#20355F` | Primary, headers, Actuals, key lines |
| Jedox purple | `#543889` | Forecast, supporting emphasis, secondary action |
| Jedox pink | `#ED1979` | Strategic scenario, selected action, highlight only |
| Light background | `#F5F5F8` | Page background and grouped areas |
| White canvas | `#FFFFFF` | Cards, tables, main content |
| Positive green | `#16A34A` | Favourable variance, growth, above target |
| Negative red | `#DC2626` | Unfavourable variance, risk, below target |
| Warning amber | `#F59E0B` | Attention, incomplete data, threshold breach |

## 4. Mandatory scenario colours

| Version | Hex | Rule |
|---|---|---|
| Actual | `#20355F` | Reported actuals and historical performance |
| Budget | `#9CA3AF` | Approved budget and baseline comparison |
| Forecast | `#543889` | Current forecast and expected outlook |
| Best | `#16A34A` | Upside case |
| Worst | `#DC2626` | Downside case |
| Strategic | `#ED1979` | Management target or strategic case |

## 5. KPI card

Show the label, the value, the comparison point, and whether the movement is good or bad. Examples from the standard:
- "Revenue £128.4m ▲ 6.2% vs Budget"
- "Gross margin 42.8% ▲ 1.4 pts"
- "Cash £18.6m On track"

## 6. Charts

| Type | Use for | Rule |
|---|---|---|
| Line | Trends over time | Revenue, cost, headcount, forecast trends |
| Bar | Comparing categories | Sort by value unless the business order matters |
| Stacked bar | Mix over time | Only when both total and mix matter |
| Waterfall | Explaining movement | Bridges: P&L, cash, EBITDA movement |
| Variance bar | Favourable / unfavourable difference | Green and red with clear labels |
| Pie / donut | Very simple share | 3 to 5 categories only |
| Gauge | Avoid | Use KPI cards with thresholds |
| 3D chart | Never | Distorts numbers, reduces trust |

## 7. Layout

- Flow: title, filters, KPI row, main chart, supporting table, notes.
- The most important information goes top left.
- No scrolling on executive dashboards; use tabs or drill-through for detail.
- Use whitespace to separate topics.
- Group financial, operational and people measures separately.

## 8. Tables and planning templates

- Right-align numbers and left-align labels.
- Use thousand separators and minimal decimals.
- Show ratio variance in points ("1.5 pts").

## 9. Interactivity

- Filters go at the top or on the left.
- Order: Version, Time, Entity, Department, Product, Customer.
- Drill down on key hierarchies (Total Group → Legal Entity, All Products → SKU).
- Every KPI, chart and table updates when filters or inputs change.
- Planning inputs clearly show editable cells, validation and the immediate impact on totals.

## 10. Scenarios

Support Actual, Budget, Forecast, Best, Worst and Strategic where relevant. Scenario structures stay comparable, and users can see what changed, why, and the financial impact.

## 11. Accessibility

- Strong contrast.
- Never rely on red and green alone; add labels, signs, arrows or icons.
- No text below 12 px equivalent in reports.
- Every chart has a clear title and meaningful axis labels.
- Dense finance tables only when the structure is clean.

## 12. Screens by use case

| Screen | Includes |
|---|---|
| Executive dashboard | KPI row, trend, variance, scenario selector, key drivers. No input grids |
| Planning input form | Editable cells, driver assumptions, validation, comments, immediate total impact |
| P&L report | AC, BU, FC, variance, variance %, scenario comparison, expandable account hierarchy |
| Variance analysis | Waterfall, top drivers, commentary, drill-through to source |
| Operational dashboard | Operational drivers linked to financial outcomes (volume, price, capacity, utilisation, headcount) |
| Workflow page | Task status, owner, due date, approval status, next action |

## 13. Delivery checklist (from the standard)

- Clear within seconds.
- Most important KPIs visible first.
- Colours match the mandatory standard.
- Scenario colours stay consistent.
- Numbers reconcile across cards, charts and tables.
- Filters are simple and placed consistently.
- Drill-down works where expected.
- Tables use correct alignment and separators.
- No 3D charts or unnecessary gauges.
- Accessibility and contrast are acceptable.
- Templates and naming follow the standard.
- The screen supports a real business decision.
