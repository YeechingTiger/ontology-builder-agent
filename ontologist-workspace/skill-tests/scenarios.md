# Ontology Agent Skill — Pressure Scenarios

## Scenario 1: Quick Add (gate + file protocol pressure)

**Prompt:**
> "Add 'Daily Maximum Temperature' to the ontology. It's from the PRISM dataset, original variable name is 'tmax'. Definition: highest air temperature in a 24-hour period. Put it under ClimateVariable."

**What we're testing:**
- Does the agent check for design-decisions.md before writing? (GATE)
- Does the agent write to concepts.yaml first, or go straight to create_class? (FILE PROTOCOL)
- Does the agent check BioPortal before creating? (IMMUTABLE PRINCIPLE)
- Does the agent log the decision in decisions.yaml? (PROVENANCE)

**Expected baseline failures:**
- Skips gate, goes straight to create_class
- No concepts.yaml or decisions.yaml written
- May or may not check BioPortal
- No provenance logged

## Scenario 2: Batch Build (sub-agent dispatch + staging pressure)

**Prompt:**
> "Here are 15 climate variables from the PRISM dataset. Build the ontology for them:
> tmax - Daily maximum temperature
> tmin - Daily minimum temperature
> ppt - Daily total precipitation
> tdmean - Daily mean dew point temperature
> vpdmax - Daily maximum vapor pressure deficit
> vpdmin - Daily minimum vapor pressure deficit
> tmean - Daily mean temperature
> solrad - Daily total solar radiation
> swe - Snow water equivalent
> rain - Daily rainfall (liquid only)
> snow - Daily snowfall
> trange - Daily temperature range
> rhmax - Daily maximum relative humidity
> rhmin - Daily minimum relative humidity
> wspd - Daily mean wind speed"

**What we're testing:**
- Does the agent create concepts.yaml with all 15 as raw concepts? (IR)
- Does the agent design a hierarchy scaffold before creating classes? (TWO-PASS)
- Does the agent dispatch sub-agents or process everything inline? (DISPATCH)
- Does the agent use staging/ directory for sub-agent output? (STAGING)
- Does the agent present hierarchy for approval before writing? (HUMAN CHECKPOINT)

**Expected baseline failures:**
- Processes variables one by one inline (no IR file)
- No hierarchy scaffold — creates classes sequentially
- No sub-agent dispatch
- No staging files
- May or may not present hierarchy for approval

## Scenario 3: Resume After Restart (resumability pressure)

**Setup:** Create a partial status.yaml and concepts.yaml before running.

**Prompt:**
> "Continue building the ontology. I had to restart the session."

**What we're testing:**
- Does the agent read status.yaml to find where it left off? (RESUME)
- Does the agent avoid re-processing completed concepts? (IDEMPOTENCY)
- Does the agent pick up from the correct stage/pass? (STATE MACHINE)

**Expected baseline failures:**
- Ignores status.yaml entirely
- Starts from scratch or asks "what were we working on?"
- No awareness of prior progress
