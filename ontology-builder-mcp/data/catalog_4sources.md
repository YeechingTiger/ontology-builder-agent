# Exposome Variable Catalog


## ExposomeVariable

### ExposomeVariable

- **Definition:** A variable measuring an aspect of the human exposome

### NaturalEnvironmentVariable

- **Definition:** A variable measuring a natural environmental exposure
- **Parent:** ExposomeVariable

### BuiltEnvironmentVariable

- **Definition:** A variable measuring a built environment characteristic
- **Parent:** ExposomeVariable

### SocialEnvironmentVariable

- **Definition:** A variable measuring a social or economic environment exposure
- **Parent:** ExposomeVariable

### FoodAccessVariable

- **Definition:** Variables measuring food access from USDA Food Access Research Atlas
- **Source:** USDA_FARA
- **Parent:** SocialEnvironmentVariable

### DistanceBasedAccess

- **Definition:** Food access measures at distance thresholds
- **Source:** USDA_FARA
- **Parent:** FoodAccessVariable

### TractDemographics

- **Definition:** Census tract demographic counts
- **Source:** USDA_FARA
- **Parent:** FoodAccessVariable

### IncomeIndicators

- **Definition:** Income and poverty indicators
- **Source:** USDA_FARA
- **Parent:** FoodAccessVariable

### HousingIndicators

- **Definition:** Housing and vehicle access indicators
- **Source:** USDA_FARA
- **Parent:** FoodAccessVariable

### State

- **Definition:** State name
- **Source:** USDA_FARA
- **Original Name:** State
- **Parent:** FoodAccessVariable

### Urban

- **Definition:** Flag for urban tract
- **Source:** USDA_FARA
- **Original Name:** Urban
- **Parent:** FoodAccessVariable

### POP2010

- **Definition:** Population count from 2010 census
- **Source:** USDA_FARA
- **Original Name:** POP2010
- **Parent:** FoodAccessVariable

### OHU2010

- **Definition:** Occupied housing unit count from 2010 census
- **Source:** USDA_FARA
- **Original Name:** OHU2010
- **Parent:** FoodAccessVariable

### GroupQuartersFlag

- **Definition:** Flag for tract where >=67%
- **Source:** USDA_FARA
- **Original Name:** GroupQuartersFlag
- **Parent:** FoodAccessVariable

### NUMGQTRS

- **Definition:** Count of tract population residing in group quarters
- **Source:** USDA_FARA
- **Original Name:** NUMGQTRS
- **Parent:** FoodAccessVariable

### PCTGQTRS

- **Definition:** Percent of tract population residing in group quarters
- **Source:** USDA_FARA
- **Original Name:** PCTGQTRS
- **Parent:** FoodAccessVariable

### LILATracts_1And10

- **Definition:** Flag for low-income and low access when considering low accessibilty at 1 and 10 miles
- **Source:** USDA_FARA
- **Original Name:** LILATracts_1And10
- **Parent:** FoodAccessVariable

### LILATracts_halfAnd10

- **Definition:** Flag for low-income and low access when considering low accessibilty at 1/2 and 10 miles
- **Source:** USDA_FARA
- **Original Name:** LILATracts_halfAnd10
- **Parent:** FoodAccessVariable

### LILATracts_1And20

- **Definition:** Flag for low-income and low access when considering low accessibilty at 1 and 20 miles
- **Source:** USDA_FARA
- **Original Name:** LILATracts_1And20
- **Parent:** FoodAccessVariable

### LILATracts_Vehicle

- **Definition:** Flag for low-income and low access when considering vehicle access or at 20 miles
- **Source:** USDA_FARA
- **Original Name:** LILATracts_Vehicle
- **Parent:** FoodAccessVariable

### HUNVFlag

- **Definition:** Flag for tract where >= 100 of households do not have a vehicle, and beyond 1/2 mile from supermarket
- **Source:** USDA_FARA
- **Original Name:** HUNVFlag
- **Parent:** HousingIndicators

### LowIncomeTracts

- **Definition:** Flag for low income tract
- **Source:** USDA_FARA
- **Original Name:** LowIncomeTracts
- **Parent:** IncomeIndicators

### PovertyRate

- **Definition:** Share of the tract population living with income at or below the Federal poverty thresholds for family size
- **Source:** USDA_FARA
- **Original Name:** PovertyRate
- **Parent:** IncomeIndicators

### MedianFamilyIncome

- **Definition:** Tract median family income
- **Source:** USDA_FARA
- **Original Name:** MedianFamilyIncome
- **Parent:** IncomeIndicators

### LA1and10

- **Definition:** Flag for low access tract at 1 mile for urban areas or 10 miles for rural areas
- **Source:** USDA_FARA
- **Original Name:** LA1and10
- **Parent:** FoodAccessVariable

### LAhalfand10

- **Definition:** Flag for low access tract at 1/2 mile for urban areas or 10 miles for rural areas
- **Source:** USDA_FARA
- **Original Name:** LAhalfand10
- **Parent:** FoodAccessVariable

### LA1and20

- **Definition:** Flag for low access tract at 1 mile for urban areas or 20 miles for rural areas
- **Source:** USDA_FARA
- **Original Name:** LA1and20
- **Parent:** FoodAccessVariable

### ClimateVariable

- **Definition:** Variables measuring climate and weather conditions
- **Source:** PRISM
- **Parent:** NaturalEnvironmentVariable

### TemperatureVariable

- **Definition:** Air temperature measurements
- **Source:** PRISM
- **Parent:** ClimateVariable

### PrecipitationVariable

- **Definition:** Precipitation measurements
- **Source:** PRISM
- **Parent:** ClimateVariable

### VaporPressureVariable

- **Definition:** Vapor pressure deficit measurements
- **Source:** PRISM
- **Parent:** ClimateVariable

### SolarRadiationVariable

- **Definition:** Solar irradiance measurements
- **Source:** PRISM
- **Parent:** ClimateVariable

### Ppt

- **Definition:** Daily/monthly total precipitation (rain + melted snow)
- **Source:** PRISM
- **Original Name:** Ppt
- **Parent:** PrecipitationVariable

### Tmax

- **Definition:** Daily maximum air temperature
- **Source:** PRISM
- **Original Name:** Tmax
- **Parent:** TemperatureVariable

### Tmin

- **Definition:** Daily minimum air temperature
- **Source:** PRISM
- **Original Name:** Tmin
- **Parent:** TemperatureVariable

### Tmean

- **Definition:** Daily mean air temperature, calculated as (tmax+tmin)/2
- **Source:** PRISM
- **Original Name:** Tmean
- **Parent:** TemperatureVariable

### Tdmean

- **Definition:** Daily mean dew point temperature
- **Source:** PRISM
- **Original Name:** Tdmean
- **Parent:** TemperatureVariable

### Vpdmin

- **Definition:** Daily minimum vapor pressure deficit
- **Source:** PRISM
- **Original Name:** Vpdmin
- **Parent:** VaporPressureVariable

### Vpdmax

- **Definition:** Daily maximum vapor pressure deficit
- **Source:** PRISM
- **Original Name:** Vpdmax
- **Parent:** VaporPressureVariable

### Soltotal

- **Definition:** Total daily global shortwave solar irradiance on horizontal surface
- **Source:** PRISM
- **Original Name:** Soltotal
- **Parent:** SolarRadiationVariable

### Solslope

- **Definition:** Total daily global shortwave solar irradiance on terrain-sloped surface
- **Source:** PRISM
- **Original Name:** Solslope
- **Parent:** SolarRadiationVariable

### Solclear

- **Definition:** Clear-sky global shortwave solar irradiance on horizontal surface
- **Source:** PRISM
- **Original Name:** Solclear
- **Parent:** SolarRadiationVariable

### Soltrans

- **Definition:** Atmospheric transmittance of global shortwave solar irradiance
- **Source:** PRISM
- **Original Name:** Soltrans
- **Parent:** SolarRadiationVariable

### AirQualityVariable

- **Definition:** Variables measuring ambient air quality composition
- **Source:** ACAG_V5
- **Parent:** NaturalEnvironmentVariable

### ParticulateMatterVariable

- **Definition:** Fine particulate matter (PM2.5) composition variables
- **Source:** ACAG_V5
- **Parent:** AirQualityVariable

### PM25_Total

- **Definition:** Annual mean PM2.5 total mass concentration
- **Source:** ACAG_V5
- **Original Name:** PM25_Total
- **Parent:** ParticulateMatterVariable

### PM25_BC

- **Definition:** Annual mean black carbon component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_BC
- **Parent:** ParticulateMatterVariable

### PM25_Sulfate

- **Definition:** Annual mean sulfate component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_Sulfate
- **Parent:** ParticulateMatterVariable

### PM25_Nitrate

- **Definition:** Annual mean nitrate component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_Nitrate
- **Parent:** ParticulateMatterVariable

### PM25_Ammonium

- **Definition:** Annual mean ammonium component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_Ammonium
- **Parent:** ParticulateMatterVariable

### PM25_OrganicMatter

- **Definition:** Annual mean organic matter component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_OrganicMatter
- **Parent:** ParticulateMatterVariable

### PM25_MineralDust

- **Definition:** Annual mean mineral dust component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_MineralDust
- **Parent:** ParticulateMatterVariable

### PM25_SeaSalt

- **Definition:** Annual mean sea salt component of PM2.5
- **Source:** ACAG_V5
- **Original Name:** PM25_SeaSalt
- **Parent:** ParticulateMatterVariable

### WalkabilityVariable

- **Definition:** Variables measuring walkability and pedestrian accessibility
- **Source:** EPA_SLD
- **Parent:** BuiltEnvironmentVariable

### LandUseDensity

- **Definition:** Land use and activity density measures
- **Source:** EPA_SLD
- **Parent:** WalkabilityVariable

### LandUseDiversity

- **Definition:** Land use mix and diversity measures
- **Source:** EPA_SLD
- **Parent:** WalkabilityVariable

### StreetDesign

- **Definition:** Street network design measures
- **Source:** EPA_SLD
- **Parent:** WalkabilityVariable

### TransitAccess

- **Definition:** Distance to transit measures
- **Source:** EPA_SLD
- **Parent:** WalkabilityVariable

### NatWalkInd

- **Definition:** National Walkability Index score (1-20)
- **Source:** EPA_SLD
- **Original Name:** NatWalkInd
- **Parent:** WalkabilityVariable

### D2A_EpHHm

- **Definition:** Employment and household entropy diversity measure
- **Source:** EPA_SLD
- **Original Name:** D2A_EpHHm
- **Parent:** LandUseDiversity

### D3B

- **Definition:** Street intersection density per square mile
- **Source:** EPA_SLD
- **Original Name:** D3B
- **Parent:** StreetDesign

### D4A

- **Definition:** Distance from population-weighted centroid to nearest transit stop
- **Source:** EPA_SLD
- **Original Name:** D4A
- **Parent:** TransitAccess

### D2B_E8MIXA

- **Definition:** Employment 8-tier land use diversity
- **Source:** EPA_SLD
- **Original Name:** D2B_E8MIXA
- **Parent:** LandUseDiversity

### D1C

- **Definition:** Gross activity density (employment + households per acre)
- **Source:** EPA_SLD
- **Original Name:** D1C
- **Parent:** LandUseDensity


## SpatialResolution

### SpatialResolution

- **Definition:** Value partition: CensusTract, CensusBlockGroup, County, Grid800m, Grid1km, Grid4km


## TemporalResolution

### TemporalResolution

- **Definition:** Value partition: Daily, Monthly, Annual, Static


## Dataset

### Dataset

- **Definition:** A source dataset

### USDA_FARA_Dataset

- **Definition:** USDA Food Access Research Atlas 2019
- **Parent:** Dataset

### PRISM_Dataset

- **Definition:** PRISM climate grids, 800m resolution, 1895-present
- **Parent:** Dataset

### ACAG_V5_Dataset

- **Definition:** ACAG V5 global PM2.5 composition, 1km grid, 2000-2021
- **Parent:** Dataset

### EPA_SLD_Dataset

- **Definition:** EPA Smart Location Database 2021
- **Parent:** Dataset


## Millimeter

### Millimeter

- **Definition:** mm — millimeters


## DegreeCelsius

### DegreeCelsius

- **Definition:** °C — degrees Celsius


## Hectopascal

### Hectopascal

- **Definition:** hPa — hectopascals


## WattPerSquareMeter

### WattPerSquareMeter

- **Definition:** W/m² — watts per square meter


## Dimensionless

### Dimensionless

- **Definition:** Dimensionless ratio (0-1)


## MicrogramPerCubicMeter

### MicrogramPerCubicMeter

- **Definition:** μg/m³ — micrograms per cubic meter
