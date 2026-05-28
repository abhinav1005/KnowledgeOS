# Dynamic Programming

Solves problems by breaking them into overlapping subproblems and caching results to avoid recomputation.

## Two approaches

**Top-down (memoization)** — recursive with a cache:
```python
from functools import lru_cache

@lru_cache(maxsize=None)
def fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)
```

**Bottom-up (tabulation)** — iterative, fill table from base cases:
```python
def fib(n: int) -> int:
    if n <= 1:
        return n
    dp = [0] * (n + 1)
    dp[1] = 1
    for i in range(2, n + 1):
        dp[i] = dp[i-1] + dp[i-2]
    return dp[n]
```

## Identifying DP problems

1. Problem asks for optimal value (min/max) or count of ways
2. Decision at each step affects future decisions
3. Optimal substructure: optimal solution to whole = optimal solutions to subproblems

## Classic problems

| Problem | State | Transition |
|---|---|---|
| 0/1 Knapsack | `dp[i][w]` = max value using items 0..i with capacity w | include or skip item i |
| Longest Common Subsequence | `dp[i][j]` = LCS of s1[:i] and s2[:j] | match or skip |
| Coin Change | `dp[amount]` = min coins to make amount | try each coin |
| Edit Distance | `dp[i][j]` = edits to convert s1[:i] to s2[:j] | insert, delete, replace |

## Space optimization

Many DP problems only look back 1-2 rows — reduce O(N²) space to O(N) by rolling the array.
