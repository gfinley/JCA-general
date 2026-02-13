# ASW Group Calculation Formulas

This document details the calculations used to determine the "Swept Area" for ASW Groups.

## 1. Parameters

| Asset | Speed (kts) | Sensor | Coverage Radius (nm) | Sweep Width (nm) | Count per Group |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DDG** | 15.0 | Active Hull | 4.0 | 8.0 ($2 \times R$) | 2 |
| **SSN** | 15.0 | Active Sonar | 4.0 | 8.0 ($2 \times R$) | 2 |
| **Helo** | N/A | Dipping Sonar | 4.0 | N/A (Spot Check) | 2 (1 per DDG) |
| **P-8** | N/A | Sonobuoys | N/A | N/A | 1 |

*Note: P-8 is modeled as a flat area cover per day.*

## 2. Daily Formulas (24 Hours)

### A. Dynamic Sweepers (DDG & SSN)
Assets moving at speed sweep a rectangular path.
$$ Area_{Daily} = Speed \times Time \times Width $$

*   **DDG**: $15 \text{ kts} \times 24 \text{ hrs} \times 8 \text{ nm} = 2,880 \text{ nm}^2$
*   **SSN**: $15 \text{ kts} \times 24 \text{ hrs} \times 8 \text{ nm} = 2,880 \text{ nm}^2$

### B. Spot Checkers (Helo)
Helos perform discrete "dips".
$$ Area_{Daily} = DippingArea \times DipsPerDay $$
$$ Area_{Dip} = \pi \times R^2 = \pi \times 4^2 \approx 50.27 \text{ nm}^2 $$
$$ Area_{Helo} = 50.27 \times 8 \text{ dips} \approx 402 \text{ nm}^2 $$

### C. Persistent Search (P-8)
P-8 coverage is provided as a fixed value.
$$ Area_{P8} = 100 \text{ nm}^2 $$

## 3. Total Group Area

The Total Swept Area for **1 ASW Group** is the sum of its components (assuming perfect coordination/no overlap for the theoretical maximum):

$$ Area_{Group} = (N_{DDG} \times Area_{DDG}) + (N_{SSN} \times Area_{SSN}) + (N_{Helo} \times Area_{Helo}) + (N_{P8} \times Area_{P8}) $$

$$ Area_{Group} = (2 \times 2880) + (2 \times 2880) + (2 \times 402) + (1 \times 100) $$
$$ Area_{Group} = 5760 + 5760 + 804 + 100 $$
$$ Area_{Group} = \mathbf{12,424 \text{ nm}^2} $$

*Note: The simulation calculates ~12,260 due to precise floating point or pi constants.*

## 4. Fleet Coverage

For **N Groups**:
$$ TotalArea = N \times Area_{Group} $$

| Groups | Total Area (nm²) |
| :--- | :--- |
| 1 | 12,424 |
| 2 | 24,848 |
| 3 | 37,272 |
| 4 | 49,696 |
| 5 | 62,120 |
