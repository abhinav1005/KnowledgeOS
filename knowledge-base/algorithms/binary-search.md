# Binary Search

Finds a target in a **sorted** array in O(log N) time by repeatedly halving the search space.

## Template

```python
def binary_search(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2  # avoids overflow vs (lo+hi)//2
        if nums[mid] == target:
            return mid
        elif nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```

## Variants

**Lower bound** — leftmost position where `nums[i] >= target`:
```python
lo, hi = 0, len(nums)
while lo < hi:
    mid = (lo + hi) // 2
    if nums[mid] < target:
        lo = mid + 1
    else:
        hi = mid
return lo
```

**Upper bound** — leftmost position where `nums[i] > target` (same pattern, change `<` to `<=`).

## Common patterns

- Search on answer space (e.g., "minimum capacity to ship packages in D days")
- Rotated sorted array — find the inflection point first
- 2D matrix search — treat as 1D array with index mapping

## Pitfalls

- Off-by-one errors in loop invariant (`lo <= hi` vs `lo < hi`)
- Choosing `hi = len(nums)` vs `hi = len(nums) - 1` depending on whether the answer can be past the last element
