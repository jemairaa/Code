# Changes

## 1. R-12 pumps no faster than the Type III hydrant

An R-12 can't pump faster than the Type III hydrant's max GPM per unit. If that GPM is blank, there's no limit.

No screenshot: this changes the math, not the screen.

## 2. Ground fuel equipment

C-300, Ground fuel truck and R-13 (C-303) carry ground fuel only, so they never fuel aircraft. Under the Fuel equipment at airfield step, list them as ground fuel only.

Screenshot: screenshots/change2-ground-fuel.png

## 3. Driving, fuel in the trucks, and colors on the map

- **Two new times** for each category: "Drive to the first aircraft" and "Move to the next aircraft". A blank time is 0.
  - After a refill there's no extra drive, because "Drive back" already brings the truck to the aircraft.
- **Fuel check:** count only the fuel in trucks that have a crew.
- **Personnel check:** when every load is fueled, say how many pieces of equipment were staffed and that it was enough.
- **Map:**
  - R-12s have a teal outline, R-11s an orange one
  - a small teal square beside each aircraft is its Type III hydrant
  - equipment drives out to its aircraft
- **Timeline:** the drive shows as its own block before the fueling.

Screenshot: screenshots/change3-driving.png (at 0:08, the R-11s are on their 15-minute drive to the first aircraft)

## 4. GPM only

Show every rate in GPM (gal/min). Nothing should say gallons per hour.

Screenshots: screenshots/change4-gpm-airfield.png and screenshots/change4-gpm-answer.png

## 5. Everything parked before Play

- On the left side of the map, give each category from the Fuel equipment at airfield step its own area, with the same name. Fillstands gets one, and so on.
- At 0:00, before Play, every piece of equipment is parked in its category's area. Nothing is at an aircraft yet.
- Equipment that has nothing to do stays parked with a gray dashed outline. Hovering over it shows the reason.

Screenshot: screenshots/change5-parked-before-play.png

## 6. Last change panel

- Before Play, the panel says "Nothing has started yet. Press Play or Next change."
- Remove "Pumping now".
- Changes that start at the same time with the same step share one line. The equipment and aircraft are listed under it.
- One piece of equipment with two hoses gets one entry, with both hoses and both aircraft.
- The running log is grouped the same way.

Screenshot: screenshots/change6-last-change.png (at 0:05)

## 7. Sortie box

- While an aircraft is flying its sortie, move it off its parking spot into a box on the map labeled "Sortie". In the box, it shows its type and number, such as "F-16C #2".
- Leave a dashed outline with its number where it was parked.
- When it lands, move it back.
- Make the box big enough for the most aircraft flying at the same time.

Screenshot: screenshots/change7-sortie-box.png (at 1:00)
