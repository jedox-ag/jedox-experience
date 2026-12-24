# Jedox Experience — v1.0.6

Build a Jedox model from an Excel file, then native Jedox canvas reports on it, through the Jedox MCP connector.
Made for a Jedox Experience session, where the person in the chat builds the model and reports themselves.
Installed, the skills are named `jedox-experience:<name>`.

## Skills

| Skill | What it does |
|---|---|
| `build-model` | An Excel or CSV file becomes a Jedox model: database, typed dimensions, a Time-type Month, cubes, Integrator ETL, the data load, rules and a live check that every number matches the file. When the model is ready it offers reports. A Sales Planning, P&L Planning or OPEX Planning file from the Experience is recognised by its structure and built straight away, with its names read from the file. "Start my Jedox MCP Experience" starts without a file: welcome, Jedox check, three use-case cards, then the file. |
| `build-reports` | Native Jedox canvas reports: dashboards, reports and planning templates. What a screen shows is designed from the business question first (the report-intelligence guide inside the skill); the layout sits on one fixed grid; the user approves a mockup before the build; every number is read live and the report is checked before hand-over. A hybrid chart is used only for a visual native Jedox cannot draw. Ready report templates for the Experience models go in `references/experience-templates/`. |
| `mcp-tools-guide` | Which Jedox MCP tool answers which question, and where its limits are. |
| `jedox-model-customisation` | Builds the company sample file for Sales, OPEX or P&L when `customise_experience_workbook` is not on the connected Jedox connector. S5 uses it; the templates and scripts are in the skill. |

## Agent

| Agent | Job |
|---|---|
| `report-checker` | An independent, read-only check of a finished report when the automatic checks cannot decide. It only reads from Jedox, never writes. |

## Install (Claude Desktop / Cowork)

1. Turn off any other plugin that has skills with the same names.
2. **Customize › Plugins › Upload plugin**, choose `jedox-experience.zip`, then start a new session.
3. Connect the Jedox MCP connector for the tenant of the session.

## Share it with the organisation

Put this folder in a git repo next to `.claude-plugin/marketplace.json` at the repo root:

```json
{ "name": "jedox-plugins", "owner": { "name": "Jedox" },
  "plugins": [ { "name": "jedox-experience", "source": "./jedox-experience", "description": "Jedox Experience" } ] }
```

Every release bumps `version` in `.claude-plugin/plugin.json`; without it, hosts keep the installed copy.
