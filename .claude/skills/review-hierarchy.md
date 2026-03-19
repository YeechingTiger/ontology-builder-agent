# Review Hierarchy

## Purpose
Visualize the current ontology structure, identify problems, and restructure the hierarchy. This is the ontologist's "step back and look at the big picture" moment.

## When to Use
- After adding a batch of classes
- When the user wants to see the current state
- Before export, to verify structure makes sense
- When hierarchy feels "wrong" (too flat, too deep, misplaced classes)

## Process

### Step 1: Get overview
Call `get_stats` for a quantitative summary.
Call `get_hierarchy` for the full tree.
Present a formatted view:

```
Ontology: SpacEO (154 classes, 4 depth levels, 2 sources)

├── SocialEnvironment
│   └── FoodEnvironment
│       └── FoodAccess (USDA_FARA) — 146 children
│           ├── LowAccessPopulation — 125 variables  ⚠️ very flat
│           ├── LowIncomeTracts — 5 variables
│           ├── TractDemographics — 9 variables
│           ├── HousingCharacteristics — 3 variables
│           └── AdministrativeFields — 4 variables
└── NaturalEnvironment
    └── Climate (PRISM) — 4 subdomains
        ├── Temperature — 4 variables
        ├── Precipitation — 1 variable
        ├── VaporPressure — 2 variables
        └── SolarRadiation — 4 variables
```

### Step 2: Identify structural issues
Flag common problems:
- **Too flat**: >20 direct children under one parent (suggest sub-grouping)
- **Too deep**: >6 levels of hierarchy (suggest flattening)
- **Orphans**: Classes with no parent and no children
- **Singletons**: Groups with only one child (unnecessary intermediate class?)
- **Imbalanced**: One branch has 100+ classes, another has 3
- **Missing intermediate classes**: Variables that could be grouped aren't

### Step 3: Suggest restructuring
For each issue, propose a fix:
- "LowAccessPopulation has 125 direct children. Suggest grouping by distance threshold (HalfMile, OneMile, TenMile, TwentyMile) and by demographic (ByRace, ByAge, ByIncome, ByHousing)."
- "AdministrativeFields (4 children) might be better as direct children of FoodAccess."

### Step 4: Execute restructuring (if user approves)
For approved changes:
- Create new intermediate classes
- Update parent_iri of affected classes via `update_class`
- Run `validate_ontology` after restructuring
- Show the updated hierarchy

## Heuristics for Good Hierarchy Design
1. **7±2 rule**: Each class should have roughly 3-12 direct children
2. **Consistent depth**: Sibling branches should have similar depth
3. **Meaningful intermediates**: Every non-leaf class should represent a real domain concept, not just an organizational bucket
4. **Genus-differentia**: Each subclass should differ from its siblings by a single distinguishing characteristic
5. **No "miscellaneous" classes**: If you need a catch-all, the grouping is wrong

## Available MCP Tools
- `get_stats` — class count, depth, sources
- `get_hierarchy` — full tree or subtree
- `get_children` — direct children of a class
- `get_ancestors` — path to root
- `search_classes` — find specific classes
- `update_class` — change parent or definition
- `create_class` — create intermediate classes
- `validate_ontology` — check after restructuring
