# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
"""Cosine similarity on three-number vectors, small enough to check by hand."""
from ch07_embeddings import cosine

a = [1, 2, 0]
for name, b in (("same direction, twice as long", [2, 4, 0]),
                ("at right angles", [0, 0, 3]),
                ("partly the same", [1, 0, 0])):
    print(f"cosine({a}, {b}) = {cosine(a, b):.3f}   {name}")
