# Currency conversion, derived entities and access rights

> **Provenance.** Folded on 2026-11-07 from the retired skill `jedox-cpm-model-builder` (case studies such as "Emma Deluxe"). This file keeps only what `build-model` does not cover. Dropped:
> - its inline `SetdataBulk` batch loading, because loads here go through the Integrator ETL;
> - its Cowork-artifact dashboard, because dashboards are `build-reports` with database-fed widgets.
>
> **Rule that applies here.** Every rule, element or data write needs the user's explicit yes first.

## 1. Mirror a provided ETL definition
**Read any provided ETL XML (e.g. `ExchangeRate.xml`) in full.** It tells you the *exact* dimension names, hierarchies and cube names the rest of the model must match (e.g. a `Currency` dimension with specific elements, a `Conversion Type` dimension, an `Exchange Rate` cube with dims `Month, Version, Conversion Type, Currency`). Mirror these names exactly; where the provided cube lacks a target-currency axis, say that the house shape keeps one (`Target Currency`, even with one target) and ask before deviating from the file.

## 2. Derive the entity from the data (enrichment)
Do the ETL transformation logic in Python (the Jedox Cloud usually can't reach local files):
1. Join order items → orders → customers → regions → product categories.
2. **Derive the legal entity from the customer's country** when the raw data has none (e.g. `Switzerland → Switzerland`, `USA → America`, else `Europe`).
3. **The entity's currency is not derived from its country.** It comes from a quoted source line (a currency column, a master list, a read-me sentence): currency-conversion, *Building it in a model*, step 0 (Rohlik_POC: the Czech entity books in EUR, not CZK). When only the country is known, the profiler builds with the country's currency as an **assumption**, shows it on the CARD and asks it per entity (`ENTITY_CURRENCY_ASSUMED`, the Entity questions, `--entity-currency`).
4. Compute `turnover = UnitPrice * Quantity`; aggregate to the chosen grain.
5. **Data-quality watch:** check for source rows whose country/product is missing from the mapping (the Emma Deluxe data has **Argentina** customers absent from Regions.csv). Don't silently drop them — add the missing element to the dimension (Argentina → America/South America/USD) and flag it for the user.

## 3. Currency conversion — the house shape (built by the profiler)
A model with more than one currency gets the currency-conversion module's house shape from `profile_excel.py` (owner decision 5; CARD lines `CURRENCY`, `CONVERSION_TYPE`, `FX_RATES`): `Currency` with `All Currencies` (every currency child at weight 0, `Unassigned` at 1) and one `> <CUR>` view per reporting currency (`LC > <CUR>` + `<CUR>` + `XXX`, Default Read `> <GC>`), the six-dimension `Exchange Rates` cube, `Conversion Type` on every line (Average / Month End / Historic / `~`), **one generic rule per reporting currency** that names no entity, no source currency and no rate (`LC / rate`, the rate read by the line's Conversion Type and the entity's `Currency` attribute, a missing rate → null), the cross rates of further reporting currencies in Exchange Rates, and the ECB rates loaded live with the file's own rates winning per key. Do not write per-entity rules with fixed rates. On the CARD each conversion rule reads `LC > <CUR> = LC ÷ rate (<cube>) (base cells[ of Input/Adjustment]; …; check value <month> <number>)`: the layer is named only when the cube has one, and the number is the R7 check cell, not a total. To add the axis to a cube that is already live, follow `currency-conversion` (*Building it in a model*, step 6) through a model change (Jedox Experience builds new models and reports only; say so in plain words).

## 4. Access-rights concept
Jedox data security lives in the protected **System** database (Users→Groups→Roles + the `#_GROUP_DIMENSION_DATA_<dim>` security cube). MCP tools generally **can't (and shouldn't) write System DB** — expect it to be declined. Deliver the concept as ready-to-apply config instead, e.g.:
- `grp_CEO`: all entities (R on each leaf).
- `grp_Sales_EU`: Europe=R, Switzerland=R, America=N (entities 1 & 3).
- `grp_Sales_US`: America=R, others=N (entity 2).
Document the exact security-cube element restrictions to enter in the Jedox admin UI.
