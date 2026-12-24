# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""What calculate() does with good, wrong, and dangerous input."""
from ch06_tools import calculate

for expression in ["1302 * 0.10 + 151 * 0.50", "0.9 ** 20", "0.9^20",
                   "1/0", '__import__("os")']:
    print(f"{expression:26} -> {calculate(expression)}")
