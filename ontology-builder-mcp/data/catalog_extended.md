# Exposome Variable Catalog


## SocialEnvironment

### SocialEnvironment

- **Definition:** Social and economic environment exposures

### FoodEnvironment

- **Definition:** Food environment variables
- **Parent:** SocialEnvironment

### FoodAccess

- **Definition:** USDA Food Access Research Atlas variables
- **Source:** USDA_FARA
- **Parent:** FoodEnvironment

### lapophalf

- **Definition:** Low access population at 1/2 mile
- **Source:** USDA_FARA
- **Original Name:** lapophalf
- **Parent:** FoodAccess

### lapop1

- **Definition:** Low access population at 1 mile
- **Source:** USDA_FARA
- **Original Name:** lapop1
- **Parent:** FoodAccess

### POP2010

- **Definition:** Population count from 2010 census
- **Source:** USDA_FARA
- **Original Name:** POP2010
- **Parent:** FoodAccess


## NaturalEnvironment

### NaturalEnvironment

- **Definition:** Natural environment exposures including climate, air quality, and geophysical factors

### Climate

- **Definition:** Climate and weather variables
- **Source:** PRISM
- **Parent:** NaturalEnvironment

### Temperature

- **Definition:** Air temperature measurements and derived variables
- **Source:** PRISM
- **Parent:** Climate

### Precipitation

- **Definition:** Precipitation measurements
- **Source:** PRISM
- **Parent:** Climate

### VaporPressure

- **Definition:** Vapor pressure and humidity variables
- **Source:** PRISM
- **Parent:** Climate

### SolarRadiation

- **Definition:** Solar irradiance measurements
- **Source:** PRISM
- **Parent:** Climate

### Ppt

- **Definition:** Daily/monthly total precipitation (rain + melted snow)
- **Source:** PRISM
- **Original Name:** Ppt
- **Parent:** Precipitation

### Tmax

- **Definition:** Daily maximum air temperature
- **Source:** PRISM
- **Original Name:** Tmax
- **Parent:** Temperature

### Tmin

- **Definition:** Daily minimum air temperature
- **Source:** PRISM
- **Original Name:** Tmin
- **Parent:** Temperature

### Tmean

- **Definition:** Daily mean air temperature, calculated as (tmax+tmin)/2
- **Source:** PRISM
- **Original Name:** Tmean
- **Parent:** Temperature

### Tdmean

- **Definition:** Daily mean dew point temperature
- **Source:** PRISM
- **Original Name:** Tdmean
- **Parent:** Temperature

### Vpdmin

- **Definition:** Daily minimum vapor pressure deficit
- **Source:** PRISM
- **Original Name:** Vpdmin
- **Parent:** VaporPressure

### Vpdmax

- **Definition:** Daily maximum vapor pressure deficit
- **Source:** PRISM
- **Original Name:** Vpdmax
- **Parent:** VaporPressure

### Soltotal

- **Definition:** Total daily global shortwave solar irradiance on a horizontal surface
- **Source:** PRISM
- **Original Name:** Soltotal
- **Parent:** SolarRadiation

### Solslope

- **Definition:** Total daily global shortwave solar irradiance on a terrain-sloped surface
- **Source:** PRISM
- **Original Name:** Solslope
- **Parent:** SolarRadiation

### Solclear

- **Definition:** Total daily clear-sky global shortwave solar irradiance on a horizontal surface
- **Source:** PRISM
- **Original Name:** Solclear
- **Parent:** SolarRadiation

### Soltrans

- **Definition:** Atmospheric transmittance of global shortwave solar irradiance
- **Source:** PRISM
- **Original Name:** Soltrans
- **Parent:** SolarRadiation
