from lib import *

THEORY("Definition", """
<p><b>Sorting</b> arranges items in a <b>total order</b> by a key. A <b>comparison sort</b> learns the order only by comparing pairs; a <b>non-comparison sort</b> (counting, radix, bucket) uses the key's digits or range directly.</p>
<p>A sort is <b>in place</b> if it uses O(1) extra memory (or O(log n) for recursion), <b>stable</b> if equal keys keep their input order, and <b>adaptive</b> if it runs faster on input that is already partly sorted.</p>
""")

THEORY("Why comparison sorts need n log n", """
<p>n items have n! possible orders. Each comparison has two outcomes, so a comparison sort is a binary decision tree with at least n! leaves. Its height — the worst-case number of comparisons — is at least log₂(n!) ≈ n log₂ n. Merge sort and heap sort reach this bound; counting and radix sort escape it by not comparing.</p>
""")

THEORY("Choosing a sort", """
<table>
<tr><th>Situation</th><th>Use</th></tr>
<tr><td>General purpose in Python</td><td><code>sorted()</code> / <code>list.sort()</code> (Timsort)</td></tr>
<tr><td>Must guarantee O(n log n) and stability</td><td>merge sort</td></tr>
<tr><td>In place, fast on average, stability not needed</td><td>quicksort with a random pivot (introsort in C++)</td></tr>
<tr><td>O(1) extra space with a worst-case guarantee</td><td>heap sort</td></tr>
<tr><td>Small integer range</td><td>counting sort</td></tr>
<tr><td>Fixed-width integers or strings</td><td>radix sort</td></tr>
<tr><td>Nearly sorted or tiny arrays</td><td>insertion sort</td></tr>
<tr><td>Data larger than memory</td><td>external merge sort: sort chunks, then k-way merge with a heap</td></tr>
</table>
""")

FAQ("What does stable mean, and when does it matter?", "<p>Equal keys keep their original order. It matters when you sort by several keys in passes, or when records already have a meaningful order (e.g. sort transactions by date, then by customer, and keep each customer's transactions in date order).</p>")
FAQ("Why is quicksort often faster than merge sort despite its O(n²) worst case?", "<p>It sorts in place with tight, cache-friendly loops and no copying. With a random or median-of-three pivot the worst case is vanishingly unlikely; library versions (introsort) switch to heap sort if recursion gets too deep.</p>")
FAQ("How would you find the k-th largest element?", "<p>Sort in O(n log n); a min-heap of size k in O(n log k); or quickselect in O(n) average. Quickselect is fastest; a heap also works on a stream.</p>")
FAQ("How do you sort data that doesn't fit in memory?", "<p>External merge sort: read chunks that fit, sort each and write it to disk, then merge all the sorted runs with a k-way merge using a min-heap of each run's current element.</p>")
FAQ("What algorithm does Python's sort use?", "<p>Timsort: it finds already-sorted runs, extends short ones with insertion sort, and merges runs cleverly. It is stable, O(n log n) worst case and O(n) on sorted input.</p>")
FAQ("Can you sort in better than O(n log n)?", "<p>Not with comparisons alone. If keys are small integers or fixed-width, counting or radix sort run in linear time.</p>")
