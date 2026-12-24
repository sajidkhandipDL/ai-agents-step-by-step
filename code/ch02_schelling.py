# From the book "AI Agents, Step by Step", Volume 1
# by Sajid Khan, Ahmed Aziz, and Hamidreza Namazi
import random

random.seed(42)          # fixed seed so your run matches the book
SIZE = 20                # the town is a 20 x 20 grid of houses
EMPTY = 0.10             # 10% of houses are empty
WANT_SAME = 0.30         # an agent is happy if at least 30% of its neighbors are like it

# 'X' and 'O' are the two groups. None is an empty house.
grid = [[None if random.random() < EMPTY else random.choice("XO")
         for _ in range(SIZE)] for _ in range(SIZE)]
start_grid = [row[:] for row in grid]     # keep a copy of the starting town


def neighbors(r, c):
    """The (up to) 8 houses around (r, c) that have someone living in them."""
    found = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            rr, cc = r + dr, c + dc
            if (dr or dc) and 0 <= rr < SIZE and 0 <= cc < SIZE and grid[rr][cc]:
                found.append(grid[rr][cc])
    return found


def share_alike(r, c):
    """What fraction of my neighbors belong to my group?"""
    others = neighbors(r, c)
    if not others:
        return 1.0
    return sum(1 for n in others if n == grid[r][c]) / len(others)


def town_similarity():
    """Average share of same-group neighbors, across every agent in town."""
    shares = [share_alike(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c]]
    return sum(shares) / len(shares)


print(f"Start: on average {town_similarity():.0%} of an agent's neighbors are alike")

for step in range(1, 101):
    # Every agent senses its neighborhood and decides whether it is happy.
    unhappy = [(r, c) for r in range(SIZE) for c in range(SIZE)
               if grid[r][c] and share_alike(r, c) < WANT_SAME]
    if not unhappy:
        print(f"Step {step}: everyone is happy, so nobody moves.")
        break

    # Every unhappy agent acts: it moves to a random empty house.
    empties = [(r, c) for r in range(SIZE) for c in range(SIZE) if not grid[r][c]]
    random.shuffle(unhappy)
    for (r, c) in unhappy:
        i = random.randrange(len(empties))
        er, ec = empties[i]
        grid[er][ec], grid[r][c] = grid[r][c], None
        empties[i] = (r, c)

    print(f"Step {step:2}: {len(unhappy):3} moved  ->  {town_similarity():.0%} alike")

print()
for row in grid:
    print(" ".join(cell or "." for cell in row))
