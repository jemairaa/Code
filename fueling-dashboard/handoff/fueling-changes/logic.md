# Fueling dashboard: how the pumping logic works

This is the fueling logic we worked out in another chat, using sample data.

The question the dashboard answers: **can this airfield fuel N aircraft loads in 24 hours?**

## 1. Inputs

- **Airfield:** fuel on hand (gal), dispersal rate (GPM), fuel dispensing method, and whether it is fighter rated.
- **All flow rates are in GPM.** Nothing is shown in gallons per hour.
- **Aircraft rows:** type, quantity, sorties per aircraft, sortie length (minutes), cool down (minutes), and an optional priority.
- **Aircraft type data:** fuel load (gal), refuel points, and GPM it can receive per point.
- **Equipment rows:** name, units, max GPM per unit, connections per unit, max GPM per connection, tank capacity (trucks), and step times in minutes:
  - position, bond, hookup, unhooking, stow
  - drive to the first aircraft, move to the next aircraft
  - trucks only: drive to the fillstand, hookup at the fillstand, unhooking at the fillstand, drive back
- **People:** head count per position, and people per piece of equipment (3).

## 2. Loads

- **One load is one full fill of one aircraft.** Each aircraft gets one load per sortie.
- **The first load is at 0:00.** Each later load is ready after the aircraft flies its sortie, lands, and cools down.
- **An aircraft's loads go in order.** Its next load waits for the one before it.

## 3. How fast a piece of equipment pumps

GPM is the lowest of these three:

- the unit's max GPM
- connections used × max GPM per connection
- connections used × the aircraft's GPM per point

Connections used = the smaller of the unit's connections and the aircraft's refuel points.

Then two limits on hydrant equipment (R-12, hose cart):

- **Type III hydrant limit:** a piece can't pump faster than the Type III hydrant's max GPM per unit. A blank GPM sets no limit.
- **Dispersal limit:** if all staffed hydrant equipment together pumps more than the airfield's dispersal rate, every hydrant piece is slowed by the same share so the total fits.

Pumping minutes = fuel load ÷ GPM, rounded up.

## 4. The steps of one fueling

1. **Drive:** "Drive to the first aircraft" for its first load, "Move to the next aircraft" after that. A blank time is 0.
2. Position the equipment.
3. Bond.
4. Hookup.
5. Pumping.
6. Unhooking.
7. Stow.

Example: F-16, 1,100 gal at 275 GPM. Pumping takes 4 min. With drive 5, position 5, bond 2, hookup 10, unhooking 5 and stow 3, the whole fueling takes 34 min.

## 5. Two routes: hydrant and truck

- **Hydrant route (R-12, hose cart):**
  - It connects at a Type III hydrant, so it never refills.
  - It draws from the airfield's fuel on hand.
  - Each staffed piece needs a free Type III hydrant. With none free, it gets no crew.
- **Truck route (R-9, R-11):**
  - It starts full and pumps from its own tank.
  - It refills at a fillstand from fuel on hand. A refill is drive to the fillstand, hookup, fill (gallons ÷ fillstand GPM, rounded up), unhooking, drive back.
  - **Refill first:** if the truck could hold the whole load but doesn't have enough, it refills before going to the aircraft. That's one trip and one hookup, instead of two of each. An empty truck always refills.
  - **Refill partway:** if the load is bigger than the tank, the truck pumps until it's empty, unhooks, refills, comes back, hooks up again, and finishes.
  - After a refill, there's no extra drive, because "Drive back" already brings it to the aircraft.
- **Two R-11s on one aircraft** (TO 00-25-172, 4.3.1):
  - Only for an aircraft with more than one refuel point.
  - If the load is bigger than a truck, two R-11s are used whenever that finishes sooner.
  - Otherwise they're used only when that finishes more than one hookup time sooner.
- **Hose cart with a Y-adapter** (TO 00-25-172, 1.2.19): it fuels two aircraft at once, and its GPM is split evenly between them. *The even split is an assumption that hasn't been confirmed.*
- **FORCE:**
  - It needs all four parts: bladder, R-18, R-19, R-20. The number of FORCE sets is the smallest count of any part.
  - It pumps at the slowest part's GPM.
  - It uses the R-20's connections and step times.

## 6. Crews

- **Pieces that can run** = people ÷ people per piece. Each crew stays with the same piece all day.
- **Which pieces get crews** is tried three ways:
  - the order listed
  - fastest first
  - the pieces the most aircraft can use, first

## 7. Who fuels what (the planner)

- **The first piece of equipment to come free picks its next aircraft.** Ties are broken in this order:
  - the aircraft that has been ready longest
  - the aircraft with fewer loads done
  - the aircraft with fewer equipment options (so equipment isn't taken from an aircraft that has no other choice)
  - the fewest truck refills
  - and so on.
- **Trucks take either the biggest load first or the quickest.** Both are tried.
- **Wait for fuel:** whether to wait for a truck that needs fewer refills is tried both ways.
- **Fixed orders are also tried:** every aircraft's first load then second, quickest first, biggest first, grouped by type, grouped by type in reverse, and by priority when the user sets priorities.
- **42 plans in all** (18 when the user fuels by priority). The best plan is the one with:
  1. the most loads done within 24 hours, then
  2. the fewest truck refills, then
  3. the fewest hookups, then
  4. the earliest finish.

## 8. Limits

- **Hard stop at 24:00.** A fueling still going at 24:00 stops there, and that load doesn't count.
- **A load is missed if:**
  - no equipment can fuel it,
  - there's not enough fuel on hand plus fuel in the trucks, or
  - no staffed piece can start before 24:00.
- **Crews working more than 14 hours get a warning only.** Nothing is stopped.
