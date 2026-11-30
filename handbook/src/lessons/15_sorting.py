from lib import *

LESSON("Basics", "The simple O(n²) sorts", """
<p>Three algorithms everyone should be able to write from memory:</p>
<ul>
<li><b>Bubble sort</b>: sweep left to right swapping neighbours that are out of order; the largest value "bubbles" to the end each pass. Stop early when a pass makes no swaps.</li>
<li><b>Selection sort</b>: find the smallest remaining value and swap it into the next position. Always n²/2 comparisons, but at most n − 1 swaps.</li>
<li><b>Insertion sort</b>: grow a sorted prefix; take the next value and shift bigger ones right until it fits — like sorting playing cards in your hand.</li>
</ul>
<p>All are O(n²), but insertion sort is O(n) on nearly sorted data and fast on tiny arrays, which is why Timsort uses it for short runs.</p>
""", practice=[912, 976])


@LD
def insertion_lesson():
    a = [5, 2, 4, 6, 1, 3]
    T("Start: the first element alone is a sorted prefix", A("a", a, ok=[0]))
    for i in range(1, len(a)):
        x, j = a[i], i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
        T(f"Insert {x}: shift larger values right, drop it at index {j + 1}", A("a", a, ok=range(i + 1), hl=[j + 1]))
    return a


LESSON("Core", "Merge sort and counting inversions", """
<p><b>Divide and conquer</b>: split the array in half, sort each half recursively, then <b>merge</b> the two sorted halves with two pointers. There are log n levels and each level does O(n) merging work, so it's always O(n log n). Taking from the left half on ties makes it <b>stable</b>.</p>
<p>The merge step sees, for free, how elements of the right half jump ahead of elements of the left half. That's exactly an <b>inversion</b> (i &lt; j but a[i] &gt; a[j]), so merge sort counts inversions in O(n log n) — the trick behind "count smaller after self" and "reverse pairs".</p>
<p>Merge sort is also the natural way to sort a <b>linked list</b> (see Sort List in the Linked List topic), because merging needs no random access.</p>
""", practice=[912, 315, 493, 775])


LESSON("Core", "Quicksort and quickselect", """
<p><b>Quicksort</b> picks a <b>pivot</b>, <b>partitions</b> the array into smaller values on the left and larger on the right, then sorts each side. It sorts in place and is usually the fastest in practice, but a bad pivot every time (e.g. the first element of sorted data) makes it O(n²) — pick a random pivot or the median of three.</p>
<p><b>Quickselect</b> partitions the same way but recurses into only the side that contains index k, so finding the k-th smallest or the median takes O(n) on average.</p>
<pre><code class="py">def partition(a, lo, hi):          # Lomuto: pivot = a[hi]
    p, i = a[hi], lo
    for j in range(lo, hi):
        if a[j] &lt; p:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]
    return i                        # pivot's final position
</code></pre>
<p><b>Heap sort</b> builds a max-heap in O(n), then repeatedly swaps the maximum to the end and sifts down: O(n log n) worst case with O(1) extra space, but not stable (see the Heap topic).</p>
""", practice=[2161, 462])


@LD
def partition_lesson():
    a = [7, 2, 9, 4, 1, 6, 5]
    lo, hi = 0, len(a) - 1
    p, i = a[hi], lo
    T(f"Pivot = {p} (last element). i marks where the next smaller value goes", A("a", a, hl=[hi], i=i))
    for j in range(lo, hi):
        if a[j] < p:
            a[i], a[j] = a[j], a[i]
            i += 1
            T(f"{a[i - 1]} < {p}: swap it into the left part", A("a", a, ok=range(lo, i), hl=[hi], i=i, j=j))
        else:
            T(f"{a[j]} ≥ {p}: leave it", A("a", a, ok=range(lo, i), hl=[hi], i=i, j=j))
    a[i], a[hi] = a[hi], a[i]
    T(f"Put the pivot at index {i}: everything left is smaller, everything right is larger", A("a", a, ok=[i], i=i))
    return i


LESSON("Core", "Counting, bucket and radix sort", """
<p>Comparison sorts can't beat O(n log n). If the keys are small integers you don't need comparisons at all:</p>
<ul>
<li><b>Counting sort</b>: count each value, then output values in order by their counts. O(n + k) for values 0..k. To keep it <b>stable</b> for records, turn counts into starting positions with a prefix sum.</li>
<li><b>Bucket sort</b>: spread values into ranges, sort each small bucket. Great for evenly spread floats.</li>
<li><b>Radix sort</b>: stable counting sort by the last digit, then the next digit, and so on. d passes of O(n + 10): linear for fixed-width keys.</li>
</ul>
""", practice=[1122, 1051, 1365, 274, 164])


@LD
def counting_lesson():
    a = [3, 1, 4, 1, 0, 3, 3]
    count = [0] * 5
    for x in a:
        count[x] += 1
    T("Count how many of each value (0..4)", A("a", a), A("count", count))
    out = []
    for v in range(5):
        out += [v] * count[v]
        T(f"Write {count[v]} copies of {v}", A("count", count, hl=[v]), A("out", out, ok=range(len(out))))
    return out


LESSON("Advanced", "Custom orders and stability", """
<p>Most "sort by a rule" problems need only a <b>key function</b>. Sort by several criteria with a tuple key, and flip a numeric criterion with a minus sign: <code>sorted(words, key=lambda w: (-freq[w], w))</code>.</p>
<p>When the rule compares two items directly (e.g. "which concatenation is larger?"), use <code>functools.cmp_to_key</code> with a function returning negative, zero or positive.</p>
<p>A sort is <b>stable</b> if equal keys keep their original order. Python's sort is stable, so you can sort by the secondary key first and the primary key second. Quicksort and heap sort are not stable.</p>
""", practice=[1636, 1356, 1985, 2948])


LESSON("Advanced", "Sorting as the first step", """
<p>Often the real algorithm starts after an O(n log n) sort: two pointers after sorting (3Sum), greedy after sorting by end time (intervals), adjacent checks (largest perimeter, minimum increments), or grouping equal keys (diagonals share i − j).</p>
<p>Always ask whether you need the full order. If you only need the k-th element, the median, or whether values form a pattern, quickselect, a heap, counting or a set may do it in O(n).</p>
""", practice=[581, 976, 1329, 945, 1630])
