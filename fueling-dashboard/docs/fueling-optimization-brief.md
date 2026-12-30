# How the Fueling Planner Works

**Question:** can this airfield fuel every load within 24 hours?

**Answer:** the planner plays out the day 112 ways and keeps the best.

## 1. One day

- Each ready aircraft gets the crewed equipment that can start soonest.
- Fuel → fly → cool down → repeat.
- Equipment is saved for aircraft with fewer options.
  *Example:* C-130 (R-11 only) gets the R-11; the F-16 takes the R-12.

## 2. What slows it down

- **People:** 1 from each category per crew
- **Trucks:** refill trips
- **Hydrants:** limited number and flow
- **FORCE:** limited to its bladder
- **24 hours:** unfinished loads are missed

## 3. The 112 ways

4 × 2 × 2 × 7 = **112**

**Who gets crews first (4)**
- Equipment most aircraft can use
- Fastest equipment
- Trucks
- Hydrant equipment

*Why:* decides what runs when people are short.

**Truck refills (2)**
- Refill right away
- Wait for a truck with fuel

*Why:* a short wait can beat a long refill.

**Big loads to hydrants (2)**
- Yes
- No

*Why:* hydrants don't run dry; trucks do.

**Fueling order (7)**
- First loads first
- Shortest first
- Biggest first
- By aircraft type
- By aircraft type, reversed
- Free equipment picks; trucks take big loads
- Free equipment picks; trucks take quick loads

*Why:* decides who waits.

## 4. The best day

1. Most loads fueled
2. Earliest finish
3. Least waiting

A strong plan, not a guaranteed best.

## 5. Reading the results

- **Yes / No:** all loads in 24 hours?
- **Warnings:** what to check
- **Timeline:** who waits, fuels and finishes, and crews per hour
