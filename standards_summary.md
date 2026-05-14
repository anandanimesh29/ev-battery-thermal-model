# Battery Safety Standards Reference

Quick reference for standards cited in this simulation.

## GB 38031-2020
**Chinese national standard — EV traction battery safety**
- Mandates thermal runaway detection and notification
- Requires no explosion/fire for 5 minutes post-TRP onset (gives occupants escape time)
- Key test: single cell trigger, monitor propagation across module
- Relevant to this model: defines TRP onset conditions and thermal thresholds

## UN38.3
**UN transport regulations for lithium batteries**
- Required for shipping Li-ion batteries internationally
- Tests: altitude simulation, thermal, vibration, shock, external short, impact, overcharge, forced discharge
- Relevant to this model: thermal test conditions (75°C storage, cycling)

## ISO 12405-4:2018
**Electrically propelled road vehicles — Li-ion battery packs and systems**
- Part 4: Performance testing for BEV/HEV applications
- Defines standard test procedures for capacity, energy, power, cycle life
- Relevant to this model: C-rate definitions and temperature measurement protocols

## GMW3172 / GMW16390
**General Motors worldwide engineering standards**
- GMW3172: Electrical component validation — environmental and durability requirements
- GMW16390: Battery system mechanical and thermal requirements
- Used as internal design gates at GM for Ultium platform programs

## ISO 26262
**Functional safety for road vehicles**
- Defines ASIL (Automotive Safety Integrity Level) requirements
- Relevant to BMS software and thermal monitoring systems
- ASIL-D required for functions that prevent thermal runaway
