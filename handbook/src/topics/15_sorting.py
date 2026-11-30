from lib import *
from functools import cmp_to_key

TOPIC(
    id="sorting", title="Sorting", glyph="↕",
    blurb="How sorting really works and how interviews use it: insertion, merge, quick and heap sort, quickselect, counting and radix sort, stability, custom comparators, and counting inversions while you merge.",
    demo_title="Merge sort: split in half, sort each half, merge the two sorted halves",
    theory="""
<h3>What it is</h3>
<p>Sorting puts items in order. Python's <code>sorted()</code> and <code>list.sort()</code> use <b>Timsort</b>: O(n log n), stable, and very fast on partly sorted data. Interviews still ask you to write the algorithms, because the ideas inside them — divide and conquer, partitioning, counting — solve many other problems.</p>
<h3>The algorithms at a glance</h3>
<table>
<tr><th>Algorithm</th><th>Best</th><th>Average</th><th>Worst</th><th>Extra space</th><th>Stable?</th></tr>
<tr><td>Bubble / insertion</td><td>O(n)</td><td>O(n²)</td><td>O(n²)</td><td>O(1)</td><td>yes</td></tr>
<tr><td>Selection</td><td>O(n²)</td><td>O(n²)</td><td>O(n²)</td><td>O(1)</td><td>no</td></tr>
<tr><td>Merge sort</td><td>O(n log n)</td><td>O(n log n)</td><td>O(n log n)</td><td>O(n)</td><td>yes</td></tr>
<tr><td>Quicksort</td><td>O(n log n)</td><td>O(n log n)</td><td>O(n²)</td><td>O(log n) stack</td><td>no</td></tr>
<tr><td>Heap sort</td><td>O(n log n)</td><td>O(n log n)</td><td>O(n log n)</td><td>O(1)</td><td>no</td></tr>
<tr><td>Counting sort</td><td>O(n + k)</td><td>O(n + k)</td><td>O(n + k)</td><td>O(n + k)</td><td>yes</td></tr>
<tr><td>Radix sort (d digits)</td><td>O(d·(n + b))</td><td>O(d·(n + b))</td><td>O(d·(n + b))</td><td>O(n + b)</td><td>yes</td></tr>
<tr><td>Timsort (Python)</td><td>O(n)</td><td>O(n log n)</td><td>O(n log n)</td><td>O(n)</td><td>yes</td></tr>
</table>
<h3>Spot the pattern</h3>
<ul>
<li>"Sort first, then …" — two pointers, greedy on intervals, grouping equal values: sorting costs O(n log n) and often turns O(n²) into O(n).</li>
<li>"k-th smallest / median" without full sorting → <b>quickselect</b> (average O(n)) or a heap.</li>
<li>"Count pairs i &lt; j with a[i] &gt; a[j]" (inversions) → count while <b>merge sort</b> merges.</li>
<li>Small integer range → <b>counting sort</b> in O(n + k); fixed-width keys → <b>radix sort</b>.</li>
<li>Order by a rule ("largest number", "by frequency then value") → a <b>key</b> function, or <code>cmp_to_key</code> when the rule compares two items.</li>
</ul>
<h3>Python gotchas</h3>
<ul>
<li><code>sorted()</code> returns a new list; <code>list.sort()</code> sorts in place and returns <code>None</code>.</li>
<li>Sort descending by one key and ascending by another with a tuple key: <code>key=lambda x: (-x[1], x[0])</code>.</li>
<li>Stability lets you sort by several keys in passes: sort by the secondary key first, then the primary.</li>
<li>Strings sort lexicographically: <code>"10" &lt; "9"</code>. Compare numeric strings by (length, string).</li>
</ul>
""")


@D
def merge_demo():
    a, b = [2, 5, 8], [1, 3, 9]
    out, i, j = [], 0, 0
    T("Two halves, each already sorted", A("left", a, i=i), A("right", b, j=j), A("merged", out))
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            out.append(a[i]); i += 1
            T(f"left[{i - 1}] = {a[i - 1]} is smaller (ties take left: stable)", A("left", a, ok=range(i), i=i), A("right", b, ok=range(j), j=j), A("merged", out, hl=[len(out) - 1]))
        else:
            out.append(b[j]); j += 1
            T(f"right[{j - 1}] = {b[j - 1]} is smaller", A("left", a, ok=range(i), i=i), A("right", b, ok=range(j), j=j), A("merged", out, hl=[len(out) - 1]))
    out += a[i:] + b[j:]
    T("One side ran out: copy the rest. Merging is O(n), and there are log n levels", A("merged", out, ok=range(len(out))))
    return out


# 1 ---------------------------------------------------------------
Q(912, "Sort an Array", "Medium", "Merge sort",
  "Sort <code>nums</code> in ascending order without the built-in sort, in O(n log n) time.",
  [(([5, 2, 3, 1],), [1, 2, 3, 5]), (([5, 1, 1, 2, 0, 0],), [0, 0, 1, 1, 2, 5]), (([-3, 7, 0, -3, 2, 9, 4],), [-3, -3, 0, 2, 4, 7, 9])],
  ("Insertion sort: take each element and shift larger ones right until it fits.", "O(n²)", "O(1)"),
  ("Merge sort: split in half, sort each half recursively, merge the two sorted halves with two pointers. Always O(n log n), and stable.", "O(n log n)", "O(n)"),
  viz=([6, 3, 8, 1, 5, 2],))


@B
def sort_array(nums):
    a = nums[:]
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a


@O
def sort_array(nums):
    def merge_sort(a):
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
        out, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                out.append(left[i]); i += 1
            else:
                out.append(right[j]); j += 1
        out += left[i:] + right[j:]
        T(f"Merged {left} and {right}", A("left", left), A("right", right), A("merged", out, ok=range(len(out))))
        return out
    return merge_sort(nums)


# 2 ---------------------------------------------------------------
Q(2161, "Partition Array According to Given Pivot", "Medium", "Three-way partition",
  "Rearrange <code>nums</code> so every element less than <code>pivot</code> comes first, then elements equal to it, then greater ones, keeping the relative order inside each group. This is the partition step at the heart of quicksort.",
  [(([9, 12, 5, 10, 14, 3, 10], 10), [9, 5, 3, 10, 10, 12, 14]), (([-3, 4, 3, 2], 2), [-3, 2, 4, 3])],
  ("Build three lists with three comprehensions and join them.", "O(n) — three passes", "O(n)"),
  ("One pass filling the result from both ends: smaller values from the left, greater values from the right (walking backwards to keep their order), and the pivot copies in the middle.", "O(n)", "O(n)"),
  viz=([4, 1, 7, 4, 2, 9], 4))


@B
def pivot_array(nums, pivot):
    return [x for x in nums if x < pivot] + [x for x in nums if x == pivot] + [x for x in nums if x > pivot]


@O
def pivot_array(nums, pivot):
    n = len(nums)
    out = [pivot] * n
    lo, hi = 0, n - 1
    for i in range(n):
        if nums[i] < pivot:
            out[lo] = nums[i]; lo += 1
        if nums[n - 1 - i] > pivot:
            out[hi] = nums[n - 1 - i]; hi -= 1
        T(f"Front sees {nums[i]}, back sees {nums[n - 1 - i]}", A("nums", nums, hl=[i, n - 1 - i]), A("out", out, ok=list(range(lo)) + list(range(hi + 1, n)), lo=lo, hi=hi))
    return out


# 3 ---------------------------------------------------------------
Q(462, "Minimum Moves to Equal Array Elements II", "Medium", "Quickselect the median",
  "In one move you add or subtract 1 from an element. Return the minimum moves to make all elements equal. The best target is the median.",
  [(([1, 2, 3],), 2), (([1, 10, 2, 9],), 16), (([4, 7, 1, 9, 3, 3, 8],), 17)],
  ("Sort, take the middle element, add up the distances.", "O(n log n)", "O(n)"),
  ("Quickselect: partition around a pivot and recurse only into the side that holds the median. Average O(n); this version uses the middle element as pivot.", "O(n) average", "O(1)"),
  viz=([7, 2, 9, 4, 1],))


@B
def min_moves2(nums):
    s = sorted(nums)
    m = s[len(s) // 2]
    return sum(abs(x - m) for x in nums)


@O
def min_moves2(nums):
    a = nums[:]
    k = len(a) // 2
    lo, hi = 0, len(a) - 1
    while lo < hi:
        p = a[(lo + hi) // 2]
        i, j = lo, hi
        while i <= j:
            while a[i] < p:
                i += 1
            while a[j] > p:
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i, j = i + 1, j - 1
        T(f"Partitioned around {p}: the median (index {k}) is in one side only", A("a", a, hl=list(range(lo, hi + 1)), lo=lo, hi=hi, k=k))
        if k <= j:
            hi = j
        elif k >= i:
            lo = i
        else:
            break
    m = a[k]
    T(f"Median = {m}; moves = total distance to it", A("a", a, ok=[k], k=k))
    return sum(abs(x - m) for x in nums)


# 4 ---------------------------------------------------------------
Q(315, "Count of Smaller Numbers After Self", "Hard", "Merge sort counts inversions",
  "For each <code>nums[i]</code>, count the elements to its right that are smaller.",
  [(([5, 2, 6, 1],), [2, 1, 1, 0]), (([-1],), [0]), (([-1, -1],), [0, 0]), (([3, 1, 4, 1, 5, 9, 2, 6],), [3, 0, 2, 0, 1, 2, 0, 0])],
  ("For each element, scan everything to its right.", "O(n²)", "O(n)"),
  ("Merge sort indices by value. When an element from the left half is placed, every element already taken from the right half is smaller and was to its right: add that count.", "O(n log n)", "O(n)"),
  viz=([5, 2, 6, 1],))


@B
def count_smaller(nums):
    return [sum(1 for y in nums[i + 1:] if y < x) for i, x in enumerate(nums)]


@O
def count_smaller(nums):
    counts = [0] * len(nums)

    def sort(idx):
        if len(idx) <= 1:
            return idx
        mid = len(idx) // 2
        left, right = sort(idx[:mid]), sort(idx[mid:])
        out, j = [], 0
        for i in left:
            while j < len(right) and nums[right[j]] < nums[i]:
                out.append(right[j]); j += 1
            counts[i] += j
            out.append(i)
        out += right[j:]
        T("Merged; each left element gained the right-half elements placed before it", A("values", [nums[i] for i in out]), A("counts", counts))
        return out
    sort(list(range(len(nums))))
    return counts


# 5 ---------------------------------------------------------------
Q(493, "Reverse Pairs", "Hard", "Count before merging",
  "Count pairs i &lt; j with nums[i] &gt; 2·nums[j].",
  [(([1, 3, 2, 3, 1],), 2), (([2, 4, 3, 5, 1],), 3), (([5, 4, 3, 2, 1],), 4)],
  ("Check every pair.", "O(n²)", "O(1)"),
  ("Merge sort. Before merging two sorted halves, walk a pointer through the right half: for each left element count right elements with left &gt; 2·right (the pointer only moves forward).", "O(n log n)", "O(n)"),
  viz=([1, 3, 2, 3, 1],))


@B
def reverse_pairs(nums):
    return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] > 2 * nums[j])


@O
def reverse_pairs(nums):
    total = 0

    def sort(a):
        nonlocal total
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])
        j = 0
        for x in left:
            while j < len(right) and x > 2 * right[j]:
                j += 1
            total += j
        T(f"Halves {left} | {right}: pairs so far = {total}", A("left", left), A("right", right), V(total=total))
        return sorted(left + right)
    sort(nums)
    return total


# 6 ---------------------------------------------------------------
Q(775, "Global and Local Inversions", "Medium", "Distance from home",
  "<code>nums</code> is a permutation of 0..n−1. Global inversions are pairs i &lt; j with nums[i] &gt; nums[j]; local inversions are adjacent ones. Return whether the counts are equal.",
  [(([1, 0, 2],), True), (([1, 2, 0],), False), (([0, 2, 1, 3, 5, 4],), True)],
  ("Count global inversions with a double loop and compare with the adjacent count.", "O(n²)", "O(1)"),
  ("Every local inversion is global, so they're equal only if no inversion spans 2+ positions: each value is at most one place from its sorted position, |nums[i] − i| ≤ 1.", "O(n)", "O(1)"),
  viz=([1, 2, 0],))


@B
def is_ideal_permutation(nums):
    n = len(nums)
    glob = sum(1 for i in range(n) for j in range(i + 1, n) if nums[i] > nums[j])
    loc = sum(1 for i in range(n - 1) if nums[i] > nums[i + 1])
    return glob == loc


@O
def is_ideal_permutation(nums):
    for i, x in enumerate(nums):
        T(f"nums[{i}] = {x} is {abs(x - i)} place(s) from home", A("nums", nums, hl=[i], i=i))
        if abs(x - i) > 1:
            return False
    return True


# 7 ---------------------------------------------------------------
Q(164, "Maximum Gap", "Medium", "Radix sort in linear time",
  "Return the largest difference between neighbours in the sorted form of <code>nums</code> (non-negative integers), in linear time. Return 0 for fewer than two elements.",
  [(([3, 6, 9, 1],), 3), (([10],), 0), (([170, 45, 75, 90, 802, 24, 2, 66],), 632)],
  ("Sort with the built-in sort and scan neighbours.", "O(n log n)", "O(n)"),
  ("LSD radix sort: stable counting sort by the ones digit, then tens, then hundreds … After d passes the list is sorted. Then scan neighbours.", "O(d · (n + 10))", "O(n)"),
  viz=([170, 45, 75, 90, 2],))


@B
def maximum_gap(nums):
    if len(nums) < 2:
        return 0
    s = sorted(nums)
    return max(b - a for a, b in zip(s, s[1:]))


@O
def maximum_gap(nums):
    if len(nums) < 2:
        return 0
    a, exp = nums[:], 1
    while max(a) // exp > 0:
        buckets = [[] for _ in range(10)]
        for x in a:
            buckets[x // exp % 10].append(x)
        a = [x for b in buckets for x in b]
        T(f"Stable pass on digit worth {exp}", A("a", a), V(digits=[x // exp % 10 for x in a]))
        exp *= 10
    return max(y - x for x, y in zip(a, a[1:]))


# 8 ---------------------------------------------------------------
Q(1122, "Relative Sort Array", "Easy", "Counting sort",
  "Sort <code>arr1</code> so that elements follow the order of <code>arr2</code> (whose elements are distinct and all in arr1); elements not in arr2 go at the end in ascending order. Values are 0..1000.",
  [(([2, 3, 1, 3, 2, 4, 6, 7, 9, 2, 19], [2, 1, 4, 3, 9, 6]), [2, 2, 2, 1, 4, 3, 3, 9, 6, 7, 19]), (([28, 6, 22, 8, 44, 17], [22, 28, 8, 6]), [22, 28, 8, 6, 17, 44])],
  ("Sort with a key: (position in arr2, value) — unknown values get position len(arr2).", "O(n log n)", "O(n)"),
  ("Counting sort: count every value, emit arr2's values by their counts, then sweep the remaining values 0..1000 in order.", "O(n + k)", "O(k)"),
  viz=([3, 1, 2, 3, 5, 1], [3, 1]))


@B
def relative_sort_array(arr1, arr2):
    pos = {x: i for i, x in enumerate(arr2)}
    return sorted(arr1, key=lambda x: (pos.get(x, len(arr2)), x))


@O
def relative_sort_array(arr1, arr2):
    count = [0] * 1001
    for x in arr1:
        count[x] += 1
    out = []
    for x in arr2:
        out += [x] * count[x]
        count[x] = 0
        T(f"Emit every {x}", A("out", out, hl=list(range(len(out) - (out.count(x)), len(out)))))
    for x in range(1001):
        out += [x] * count[x]
    T("Then the leftovers in ascending order", A("out", out, ok=range(len(out))))
    return out


# 9 ---------------------------------------------------------------
Q(1051, "Height Checker", "Easy", "Counting sort",
  "Students should stand in non-decreasing height order. Return how many positions differ from the sorted order. Heights are 1..100.",
  [(([1, 1, 4, 2, 1, 3],), 3), (([5, 1, 2, 3, 4],), 5), (([1, 2, 3, 4, 5],), 0)],
  ("Sort a copy and compare position by position.", "O(n log n)", "O(n)"),
  ("Count each height, then walk the heights in order to produce the expected line without sorting.", "O(n + k)", "O(k)"),
  viz=([1, 1, 4, 2, 1, 3],))


@B
def height_checker(heights):
    return sum(a != b for a, b in zip(heights, sorted(heights)))


@O
def height_checker(heights):
    count = [0] * 101
    for h in heights:
        count[h] += 1
    expected = [h for h in range(101) for _ in range(count[h])]
    wrong = [i for i in range(len(heights)) if heights[i] != expected[i]]
    T("Expected order from the counts; mismatches in red", A("heights", heights, bad=wrong), A("expected", expected))
    return len(wrong)


# 10 --------------------------------------------------------------
Q(1365, "How Many Numbers Are Smaller Than the Current Number", "Easy", "Counting + prefix sums",
  "For each element, count how many elements in the array are strictly smaller. Values are 0..100.",
  [(([8, 1, 2, 2, 3],), [4, 0, 1, 1, 3]), (([6, 5, 4, 8],), [2, 1, 0, 3]), (([7, 7, 7, 7],), [0, 0, 0, 0])],
  ("Compare every pair.", "O(n²)", "O(n)"),
  ("Count each value; a prefix sum of the counts tells how many values are below each value.", "O(n + k)", "O(k)"),
  viz=([8, 1, 2, 2, 3],))


@B
def smaller_numbers_than_current(nums):
    return [sum(1 for y in nums if y < x) for x in nums]


@O
def smaller_numbers_than_current(nums):
    count = [0] * 102
    for x in nums:
        count[x + 1] += 1
    for v in range(1, 102):
        count[v] += count[v - 1]
    T("count[v] now = how many numbers are below v", A("count[0..9]", count[:10]))
    return [count[x] for x in nums]


# 11 --------------------------------------------------------------
Q(274, "H-Index", "Medium", "Bucket counts",
  "Given citation counts, return the largest h such that at least h papers have at least h citations each.",
  [(([3, 0, 6, 1, 5],), 3), (([1, 3, 1],), 1), (([0, 0],), 0), (([10, 8, 5, 4, 3],), 4)],
  ("Sort descending; h is the last position i (1-based) where the i-th paper has ≥ i citations.", "O(n log n)", "O(n)"),
  ("Counting sort with n + 1 buckets (anything above n goes in bucket n), then walk down from n adding papers until the total reaches the bucket index.", "O(n)", "O(n)"),
  viz=([3, 0, 6, 1, 5],))


@B
def h_index(citations):
    s = sorted(citations, reverse=True)
    h = 0
    for i, c in enumerate(s, 1):
        if c >= i:
            h = i
    return h


@O
def h_index(citations):
    n = len(citations)
    bucket = [0] * (n + 1)
    for c in citations:
        bucket[min(c, n)] += 1
    total = 0
    for h in range(n, -1, -1):
        total += bucket[h]
        T(f"{total} papers have ≥ {h} citations", A("bucket", bucket, hl=[h], h=h))
        if total >= h:
            return h
    return 0


# 12 --------------------------------------------------------------
Q(1636, "Sort Array by Increasing Frequency", "Easy", "Tuple sort key",
  "Sort by how often each value appears (rarer first); ties go to the larger value first.",
  [(([1, 1, 2, 2, 2, 3],), [3, 1, 1, 2, 2, 2]), (([2, 3, 1, 3, 2],), [1, 3, 3, 2, 2]), (([-1, 1, -6, 4, 5, -6, 1, 4, 1],), [5, -1, 4, 4, -6, -6, 1, 1, 1])],
  ("Selection sort with a comparison that counts frequencies each time.", "O(n³)", "O(n)"),
  ("Count once with a Counter, then sort with the key (frequency, −value).", "O(n log n)", "O(n)"),
  viz=([2, 3, 1, 3, 2],))


@B
def frequency_sort(nums):
    a = nums[:]
    for i in range(len(a)):
        best = i
        for j in range(i + 1, len(a)):
            if (a.count(a[j]), -a[j]) < (a.count(a[best]), -a[best]):
                best = j
        a[i], a[best] = a[best], a[i]
    return a


@O
def frequency_sort(nums):
    from collections import Counter
    freq = Counter(nums)
    out = sorted(nums, key=lambda x: (freq[x], -x))
    T("Key = (frequency, −value)", M("freq", dict(freq)), A("sorted", out, ok=range(len(out))))
    return out


# 13 --------------------------------------------------------------
Q(1356, "Sort Integers by The Number of 1 Bits", "Easy", "Multi-key sort",
  "Sort by the number of 1s in the binary form, then by value.",
  [(([0, 1, 2, 3, 4, 5, 6, 7, 8],), [0, 1, 2, 4, 8, 3, 5, 6, 7]), (([1024, 512, 256, 128, 64, 32, 16, 8, 4, 2, 1],), [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024])],
  ("Insertion sort comparing (bit count, value) pairs.", "O(n²)", "O(1)"),
  ("One built-in sort with the key (popcount, value).", "O(n log n)", "O(n)"),
  viz=([3, 8, 5, 1],))


@B
def sort_by_bits(arr):
    a = arr[:]
    key = lambda x: (bin(x).count("1"), x)
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and key(a[j]) > key(x):
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a


@O
def sort_by_bits(arr):
    out = sorted(arr, key=lambda x: (bin(x).count("1"), x))
    T("Sorted by (number of 1 bits, value)", A("sorted", out, ok=range(len(out))), A("bits", [bin(x).count("1") for x in out]))
    return out


# 14 --------------------------------------------------------------
Q(1985, "Find the Kth Largest Integer in the Array", "Medium", "Compare numeric strings",
  "<code>nums</code> holds integers written as strings without leading zeros (possibly huge). Return the k-th largest as a string.",
  [((["3", "6", "7", "10"], 4), '3'), ((["2", "21", "12", "1"], 3), '2'), ((["0", "0"], 2), '0')],
  ("Convert to int, sort, convert back (fine in Python, impossible in many languages for 100-digit numbers).", "O(n log n · L)", "O(n · L)"),
  ("Never convert: a longer string is a bigger number, and equal lengths compare as strings. Sort by the key (length, string).", "O(n log n · L)", "O(n)"),
  viz=(["3", "6", "7", "10"], 2))


@B
def kth_largest_number(nums, k):
    return str(sorted(int(x) for x in nums)[-k])


@O
def kth_largest_number(nums, k):
    s = sorted(nums, key=lambda x: (len(x), x))
    T(f"Sorted by (length, text); answer is {k} from the end", A("sorted", s, hl=[len(s) - k]))
    return s[-k]


# 15 --------------------------------------------------------------
Q(581, "Shortest Unsorted Continuous Subarray", "Medium", "Running max from the left, min from the right",
  "Find the shortest subarray that, if sorted, makes the whole array sorted. Return its length.",
  [(([2, 6, 4, 8, 10, 9, 15],), 5), (([1, 2, 3, 4],), 0), (([1],), 0), (([1, 3, 2, 2, 2],), 4)],
  ("Sort a copy; the answer spans the first to the last position that differs.", "O(n log n)", "O(n)"),
  ("Left to right, any element below the running max must move: the last one is the right end. Right to left, any element above the running min: the last one is the left end.", "O(n)", "O(1)"),
  viz=([2, 6, 4, 8, 10, 9, 15],))


@B
def find_unsorted_subarray(nums):
    s = sorted(nums)
    diff = [i for i in range(len(nums)) if nums[i] != s[i]]
    return diff[-1] - diff[0] + 1 if diff else 0


@O
def find_unsorted_subarray(nums):
    n = len(nums)
    hi, run_max = -1, float("-inf")
    for i in range(n):
        if nums[i] < run_max:
            hi = i
        run_max = max(run_max, nums[i])
    lo, run_min = 0, float("inf")
    for i in range(n - 1, -1, -1):
        if nums[i] > run_min:
            lo = i
        run_min = min(run_min, nums[i])
    T("The window that must be sorted", A("nums", nums, hl=list(range(lo, hi + 1)), lo=lo, hi=hi))
    return hi - lo + 1 if hi >= 0 else 0


# 16 --------------------------------------------------------------
Q(976, "Largest Perimeter Triangle", "Easy", "Sort, then check neighbours",
  "Return the largest perimeter of a triangle with non-zero area made from three of the lengths, or 0.",
  [(([2, 1, 2],), 5), (([1, 2, 1, 10],), 0), (([3, 6, 2, 3],), 8)],
  ("Try every triple.", "O(n³)", "O(1)"),
  ("Sort descending. For the largest side a[i], the best partners are the next two largest: if a[i] &lt; a[i+1] + a[i+2] that's the answer; otherwise a[i] can never be used.", "O(n log n)", "O(1)"),
  viz=([3, 6, 2, 3],))


@B
def largest_perimeter(nums):
    best, n = 0, len(nums)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                a, b, c = sorted((nums[i], nums[j], nums[k]))
                if a + b > c:
                    best = max(best, a + b + c)
    return best


@O
def largest_perimeter(nums):
    a = sorted(nums, reverse=True)
    for i in range(len(a) - 2):
        T(f"Is {a[i]} < {a[i + 1]} + {a[i + 2]}?", A("sorted desc", a, hl=[i, i + 1, i + 2], i=i))
        if a[i] < a[i + 1] + a[i + 2]:
            return a[i] + a[i + 1] + a[i + 2]
    return 0


# 17 --------------------------------------------------------------
Q(1329, "Sort the Matrix Diagonally", "Medium", "Group by i − j",
  "Sort each top-left to bottom-right diagonal of the matrix in ascending order.",
  [(([[3, 3, 1, 1], [2, 2, 1, 2], [1, 1, 1, 2]],), [[1, 1, 1, 1], [1, 2, 2, 2], [1, 2, 3, 3]]), (([[11, 25, 66, 1, 69, 7], [23, 55, 17, 45, 15, 52], [75, 31, 36, 44, 58, 8], [22, 27, 33, 25, 68, 4], [84, 28, 14, 11, 5, 50]],), [[5, 17, 4, 1, 52, 7], [11, 11, 25, 45, 8, 69], [14, 23, 25, 44, 58, 15], [22, 27, 31, 36, 50, 66], [84, 28, 75, 33, 55, 68]])],
  ("For each diagonal start, collect its cells, sort them, write them back.", "O(m·n·log min(m, n))", "O(min(m, n))"),
  ("Cells on one diagonal share i − j. Bucket all values by i − j, sort each bucket descending, then pop from the end while filling the matrix row by row.", "O(m·n·log min(m, n))", "O(m·n)"),
  viz=([[3, 3, 1], [2, 2, 1], [1, 1, 1]],))


@B
def diagonal_sort(mat):
    m, n = len(mat), len(mat[0])
    out = [row[:] for row in mat]
    starts = [(i, 0) for i in range(m)] + [(0, j) for j in range(1, n)]
    for si, sj in starts:
        cells = []
        i, j = si, sj
        while i < m and j < n:
            cells.append(out[i][j]); i += 1; j += 1
        cells.sort()
        i, j = si, sj
        for v in cells:
            out[i][j] = v; i += 1; j += 1
    return out


@O
def diagonal_sort(mat):
    m, n = len(mat), len(mat[0])
    diag = {}
    for i in range(m):
        for j in range(n):
            diag.setdefault(i - j, []).append(mat[i][j])
    for d in diag:
        diag[d].sort(reverse=True)
    out = [[diag[i - j].pop() for j in range(n)] for i in range(m)]
    T("Each diagonal (same i − j) is now sorted", G("before", mat), G("after", out))
    return out


# 18 --------------------------------------------------------------
Q(2948, "Make Lexicographically Smallest Array by Swapping Elements", "Medium", "Sort, group, redistribute",
  "You may swap nums[i] and nums[j] whenever |nums[i] − nums[j]| ≤ limit, any number of times. Return the lexicographically smallest array you can reach.",
  [(([1, 5, 3, 9, 8], 2), [1, 3, 5, 8, 9]), (([1, 7, 6, 18, 2, 1], 3), [1, 6, 7, 18, 1, 2]), (([1, 7, 28, 19, 10], 3), [1, 7, 28, 19, 10])],
  ("Link every pair of positions whose values are within <code>limit</code> (swaps chain, so linked positions form groups), then sort each group's values into its positions.", "O(n²)", "O(n)"),
  ("Sort the values: consecutive values within <code>limit</code> form groups that can be freely reordered. For each group, put its values in ascending order into its original positions, also sorted.", "O(n log n)", "O(n)"),
  viz=([1, 5, 3, 9, 8], 2))


@B
def lexicographically_smallest_array(nums, limit):
    n = len(nums)
    group = list(range(n))

    def find(x):
        while group[x] != x:
            x = group[x]
        return x
    for i in range(n):
        for j in range(i + 1, n):
            if abs(nums[i] - nums[j]) <= limit:
                group[find(i)] = find(j)
    members = {}
    for i in range(n):
        members.setdefault(find(i), []).append(i)
    out = nums[:]
    for pos in members.values():
        for p, v in zip(sorted(pos), sorted(nums[i] for i in pos)):
            out[p] = v
    return out


@O
def lexicographically_smallest_array(nums, limit):
    order = sorted(range(len(nums)), key=lambda i: nums[i])
    out = nums[:]
    start = 0
    for k in range(1, len(order) + 1):
        if k == len(order) or nums[order[k]] - nums[order[k - 1]] > limit:
            group = order[start:k]
            for pos, val in zip(sorted(group), sorted(nums[i] for i in group)):
                out[pos] = val
            T(f"Group {[nums[i] for i in group]} fills positions {sorted(group)}", A("out", out, hl=sorted(group)))
            start = k
    return out


# 19 --------------------------------------------------------------
Q(945, "Minimum Increment to Make Array Unique", "Medium", "Sort, then push each up",
  "In one move you increase any element by 1. Return the minimum moves to make every value unique.",
  [(([1, 2, 2],), 1), (([3, 2, 1, 2, 1, 7],), 6), (([0, 0, 0, 0],), 6)],
  ("Keep a set of used values; bump each element up until it's free.", "O(n²) in the worst case", "O(n)"),
  ("Sort. Each element must be at least one more than the previous final value: raise it there if needed and add the difference.", "O(n log n)", "O(1)"),
  viz=([3, 2, 1, 2, 1, 7],))


@B
def min_increment_for_unique(nums):
    used, moves = set(), 0
    for x in nums:
        while x in used:
            x += 1
            moves += 1
        used.add(x)
    return moves


@O
def min_increment_for_unique(nums):
    a = sorted(nums)
    moves, prev = 0, -1
    out = []
    for x in a:
        target = max(x, prev + 1)
        moves += target - x
        prev = target
        out.append(target)
        T(f"{x} → {target} (+{target - x})", A("sorted", a, hl=[len(out) - 1]), A("final", out), V(moves=moves))
    return moves


# 20 --------------------------------------------------------------
Q(1630, "Arithmetic Subarrays", "Medium", "Sort each query, or check without sorting",
  "For each query (l[i], r[i]), return whether nums[l..r] can be rearranged into an arithmetic sequence.",
  [(([4, 6, 5, 9, 3, 7], [0, 0, 2], [2, 3, 5]), [True, False, True]), (([-12, -9, -3, -12, -6, 15, 20, -25, -20, -15, -10], [0, 1, 6, 4, 8, 7], [4, 4, 9, 7, 9, 10]), [False, True, False, False, True, True])],
  ("Sort each query's slice and check the gaps are equal.", "O(q · n log n)", "O(n)"),
  ("No sort needed: the step must be (max − min)/(len − 1), and every value min + k·step must appear exactly once — check with a set.", "O(q · n)", "O(n)"),
  viz=([4, 6, 5, 9, 3, 7], [0], [2]))


@B
def check_arithmetic_subarrays(nums, l, r):
    out = []
    for a, b in zip(l, r):
        s = sorted(nums[a:b + 1])
        out.append(all(s[i + 1] - s[i] == s[1] - s[0] for i in range(len(s) - 1)))
    return out


@O
def check_arithmetic_subarrays(nums, l, r):
    out = []
    for a, b in zip(l, r):
        sub = nums[a:b + 1]
        lo, hi, n = min(sub), max(sub), len(sub)
        if (hi - lo) % (n - 1):
            ok = False
        elif hi == lo:
            ok = True
        else:
            step = (hi - lo) // (n - 1)
            seen = set(sub)
            ok = len(seen) == n and all((x - lo) % step == 0 for x in seen)
        T(f"nums[{a}..{b}]: min {lo}, max {hi} → {ok}", A("nums", nums, hl=list(range(a, b + 1))))
        out.append(ok)
    return out
