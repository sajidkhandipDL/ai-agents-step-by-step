# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
import random

random.seed(7)            # same "random" weather every run, so your output matches the book

GOAL = 70.0               # the temperature we want, in °F
room = 64.0               # the room starts cold
heater_on = False

for minute in range(1, 21):
    # 1. SENSE: read the thermometer
    temp = room

    # 2. THINK: compare what we sense with the goal
    if temp < GOAL - 1:
        decision = "heat on"
    elif temp > GOAL + 1:
        decision = "heat off"
    else:
        decision = "wait"

    # 3. ACT: flip the switch (or leave it alone)
    if decision == "heat on":
        heater_on = True
    elif decision == "heat off":
        heater_on = False

    status = "ON" if heater_on else "off"
    print(f"minute {minute:2}: {temp:5.1f}°F  ->  {decision:8}  (heater {status})")

    # The world reacts. This part is the room, not the agent.
    room += 0.8 if heater_on else -0.5
    room += random.uniform(-0.2, 0.2)    # a door opens, the sun comes out...

    # 4. CHECK happens on the next pass: we sense again and see if it worked.
