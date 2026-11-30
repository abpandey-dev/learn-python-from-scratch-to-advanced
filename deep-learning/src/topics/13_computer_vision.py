from lib import *
import math
import numpy as np

TOPIC(
    id="computer-vision", title="Computer Vision: Segmentation, Detection & Beyond", glyph="👁",
    blurb="What computer-vision interviews test: segmentation metrics (pixel accuracy, mIoU, Dice), masks, connected components and RLE, preprocessing and augmentation with boxes, YOLO letterboxing, U-Net shapes, receptive fields, dilated convolutions, anchors and box offsets, focal loss, detection mAP, keypoint heatmaps, Grad-CAM and CLIP zero-shot classification.",
    theory="""
<h3>Cheat sheet</h3>
<pre><code class="py">IoU  = |A ∩ B| / |A ∪ B|        Dice = 2|A ∩ B| / (|A| + |B|)     # Dice = 2·IoU / (1 + IoU)
mIoU = mean over classes of IoU (the standard segmentation metric)
receptive field  rf += (k − 1) · dilation · jump;   jump *= stride
box offsets      dx = (gx − ax)/aw,  dw = log(gw / aw)
focal loss       −α (1 − p_t)^γ · log p_t       # down-weights easy examples
Grad-CAM         ReLU( Σ_k mean(∂y/∂A_k) · A_k )</code></pre>
<p>Libraries: <code>torchvision</code> (models, transforms v2 with boxes and masks), <code>albumentations</code>, <code>ultralytics</code> (YOLO), <code>segmentation_models_pytorch</code>, <code>timm</code>, <code>open_clip</code>, <code>pycocotools</code> for COCO metrics.</p>
""")


def r4(x):
    return [round(float(v), 4) for v in x]


Q(None, "Pixel Accuracy and Mean IoU", "Medium", "The standard segmentation scores",
  "Given true and predicted label masks with k classes, return pixel accuracy, each class's IoU (None if the class appears in neither mask) and the mean IoU over the classes that appear, rounded to 4. Pixel accuracy looks great when the background dominates; mIoU doesn't.",
  [(([[0, 0, 0, 0], [0, 1, 1, 0], [0, 1, 1, 2], [0, 0, 2, 2]], [[0, 0, 0, 0], [0, 1, 0, 0], [0, 1, 1, 2], [0, 0, 0, 2]], 4), (0.875, [0.8182, 0.75, 0.6667, None], 0.7449))],
  ("Count intersections and unions per class with loops.", "O(k · H · W)", "O(k)"),
  ("A confusion matrix from <code>np.bincount</code>; IoU = diag / (row + col − diag).", "O(H · W + k²)", "O(k²)"),
  viz=(([[0, 1], [1, 1]], [[0, 1], [0, 1]], 2)))


@B
def seg_metrics(true, pred, k):
    flat_t = [v for row in true for v in row]
    flat_p = [v for row in pred for v in row]
    acc = sum(a == b for a, b in zip(flat_t, flat_p)) / len(flat_t)
    ious = []
    for c in range(k):
        inter = sum(1 for a, b in zip(flat_t, flat_p) if a == c and b == c)
        union = sum(1 for a, b in zip(flat_t, flat_p) if a == c or b == c)
        ious.append(inter / union if union else None)
    present = [v for v in ious if v is not None]
    return (round(acc, 4), [None if v is None else round(v, 4) for v in ious], round(sum(present) / len(present), 4))


@O
def seg_metrics(true, pred, k):
    t, p = np.array(true).ravel(), np.array(pred).ravel()
    cm = np.bincount(k * t + p, minlength=k * k).reshape(k, k)
    inter = np.diag(cm)
    union = cm.sum(0) + cm.sum(1) - inter
    with np.errstate(invalid="ignore", divide="ignore"):
        iou = inter / union
    return (round(float(inter.sum() / cm.sum()), 4), [round(float(v), 4) if u else None for v, u in zip(iou, union)],
            round(float(np.nanmean(np.where(union > 0, iou, np.nan))), 4))


Q(None, "Dice Score and Soft Dice Loss", "Easy", "The loss most segmentation models train with",
  "For a binary true mask and predicted probabilities, return the hard Dice score 2|A∩B|/(|A|+|B|) after thresholding at <code>thr</code>, and the soft Dice loss 1 − (2·Σ t·p + 1) / (Σ t + Σ p + 1), which uses the probabilities directly so it can be differentiated. Round to 4.",
  [(([[0, 1, 1, 0], [0, 1, 1, 0], [0, 0, 1, 0]], [[0.1, 0.9, 0.8, 0.2], [0.3, 0.7, 0.4, 0.1], [0.0, 0.2, 0.9, 0.6]], 0.5), (0.8, 0.25))],
  ("Sums over every pixel in loops.", "O(H · W)", "O(1)"),
  ("NumPy sums on the arrays.", "O(H · W)", "O(H · W)"),
  viz=(([[1, 0]], [[0.8, 0.3]], 0.5)))


@B
def dice(true, prob, thr):
    inter = a = b = st = sp = stp = 0.0
    for tr, pr in zip(true, prob):
        for t, p in zip(tr, pr):
            hard = 1 if p >= thr else 0
            inter += t * hard
            a += t
            b += hard
            st, sp, stp = st + t, sp + p, stp + t * p
    return (round(2 * inter / (a + b), 4), round(1 - (2 * stp + 1) / (st + sp + 1), 4))


@O
def dice(true, prob, thr):
    t, p = np.array(true, dtype=float), np.array(prob)
    h = (p >= thr).astype(float)
    return (round(float(2 * (t * h).sum() / (t.sum() + h.sum())), 4), round(float(1 - (2 * (t * p).sum() + 1) / (t.sum() + p.sum() + 1)), 4))


Q(None, "Count Objects With Connected Components", "Medium", "Turn a mask into separate objects",
  "Group the foreground pixels (1s) into 4-connected components. Return how many there are and their sizes, largest first. This is how a semantic mask becomes instance counts (cells, cracks, defects).",
  [(([[1, 1, 0, 0, 1], [1, 0, 0, 1, 1], [0, 0, 1, 0, 0], [1, 0, 1, 1, 0], [1, 0, 0, 0, 0]],), (4, [3, 3, 3, 2]))],
  ("Breadth-first search from each unvisited foreground pixel.", "O(H · W)", "O(H · W)"),
  ("<code>scipy.ndimage.label</code> and <code>np.bincount</code>.", "O(H · W)", "O(H · W)"),
  viz=(([[1, 0], [0, 1]],)))


@B
def components(mask):
    H, W = len(mask), len(mask[0])
    seen = [[False] * W for _ in range(H)]
    sizes = []
    for i in range(H):
        for j in range(W):
            if mask[i][j] == 1 and not seen[i][j]:
                seen[i][j] = True
                queue, size = [(i, j)], 0
                while queue:
                    y, x = queue.pop()
                    size += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < H and 0 <= nx < W and mask[ny][nx] == 1 and not seen[ny][nx]:
                            seen[ny][nx] = True
                            queue.append((ny, nx))
                sizes.append(size)
    return (len(sizes), sorted(sizes, reverse=True))


@O
def components(mask):
    from scipy import ndimage
    labels, n = ndimage.label(np.array(mask))
    return (int(n), sorted(np.bincount(labels.ravel())[1:].tolist(), reverse=True))


Q(None, "Bounding Box From a Mask", "Easy", "Instance masks to detection boxes",
  "In a labelled mask (0 = background, 1, 2, … = objects), return each object's label and box (x_min, y_min, x_max, y_max), inclusive pixel coordinates, sorted by label.",
  [(([[0, 0, 0, 0, 0, 0], [0, 1, 1, 0, 0, 0], [0, 1, 1, 0, 2, 0], [0, 0, 1, 0, 2, 2], [0, 0, 0, 0, 0, 2]],), [(1, (1, 1, 2, 3)), (2, (4, 2, 5, 4))])],
  ("One pass, updating min and max per label.", "O(H · W)", "O(k)"),
  ("<code>np.nonzero</code> per label.", "O(k · H · W)", "O(H · W)"),
  viz=(([[0, 1], [1, 1]],)))


@B
def mask_boxes(mask):
    boxes = {}
    for y, row in enumerate(mask):
        for x, v in enumerate(row):
            if v:
                x0, y0, x1, y1 = boxes.get(v, (x, y, x, y))
                boxes[v] = (min(x0, x), min(y0, y), max(x1, x), max(y1, y))
    return [(k, boxes[k]) for k in sorted(boxes)]


@O
def mask_boxes(mask):
    m = np.array(mask)
    out = []
    for k in np.unique(m[m > 0]):
        ys, xs = np.nonzero(m == k)
        out.append((int(k), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))))
    return out


Q(None, "Run-Length Encode a Mask", "Easy", "How COCO and Kaggle store masks",
  "Flatten the binary mask row by row and return the runs of 1s as a flat list [start, length, start, length, …] with 1-based starts. Long masks shrink to a few numbers.",
  [(([[0, 1, 1, 0], [0, 0, 1, 1], [1, 1, 0, 0]],), [2, 2, 7, 4]), (([[0, 0], [0, 0]],), [])],
  ("Walk the pixels, opening and closing runs.", "O(H · W)", "O(runs)"),
  ("<code>np.diff</code> on the padded flat mask finds every run boundary.", "O(H · W)", "O(H · W)"),
  viz=(([[1, 0], [1, 1]],)))


@B
def rle(mask):
    flat = [v for row in mask for v in row]
    out, start = [], None
    for i, v in enumerate(flat + [0]):
        if v == 1 and start is None:
            start = i
        elif v == 0 and start is not None:
            out += [start + 1, i - start]
            start = None
    return out


@O
def rle(mask):
    flat = np.concatenate([[0], np.array(mask).ravel(), [0]])
    edges = np.flatnonzero(np.diff(flat)) + 1
    edges[1::2] -= edges[::2]
    return edges.tolist()


Q(None, "Normalise an Image for a Pretrained Model", "Easy", "ImageNet mean and std",
  "Pretrained backbones expect pixels scaled to [0, 1], normalised per channel with the ImageNet mean and std, and laid out channels-first (C, H, W). Convert an H×W×3 image of 0–255 values and return the result rounded to 4.",
  [(([[[255, 0, 0], [0, 255, 0]], [[0, 0, 255], [128, 128, 128]]], [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]), [[[2.2489, -2.1179], [-2.1179, 0.0741]], [[-2.0357, 2.4286], [-2.0357, 0.2052]], [[-1.8044, -1.8044], [2.64, 0.4265]]])],
  ("Triple loop over channels, rows and columns.", "O(H · W · C)", "O(H · W · C)"),
  ("Broadcast, then <code>transpose(2, 0, 1)</code>.", "O(H · W · C)", "O(H · W · C)"),
  viz=(([[[255, 255, 255]]], [0.5, 0.5, 0.5], [0.5, 0.5, 0.5])))


@B
def normalise(img, mean, std):
    H, W = len(img), len(img[0])
    return [[[round((img[y][x][c] / 255 - mean[c]) / std[c], 4) for x in range(W)] for y in range(H)] for c in range(3)]


@O
def normalise(img, mean, std):
    a = (np.array(img) / 255 - np.array(mean)) / np.array(std)
    return a.transpose(2, 0, 1).round(4).tolist()


Q(None, "Flip an Image and Its Boxes", "Easy", "Augmentation must move the labels too",
  "Horizontally flip a grayscale image and update each box (x0, y0, x1, y1), given in pixel-edge coordinates on an image of width W: the new box is (W − x1, y0, W − x0, y1). Forgetting the labels is a classic augmentation bug.",
  [(([[1, 2, 3, 4], [5, 6, 7, 8]], [(0, 0, 1, 2), (1, 0, 4, 1)]), ([[4, 3, 2, 1], [8, 7, 6, 5]], [(3, 0, 4, 2), (0, 0, 3, 1)]))],
  ("Reverse each row; rebuild each box.", "O(H · W + b)", "O(H · W)"),
  ("<code>img[:, ::-1]</code> and vectorised box maths.", "O(H · W + b)", "O(H · W)"),
  viz=(([[1, 2]], [(0, 0, 1, 1)])))


@B
def hflip(img, boxes):
    W = len(img[0])
    return ([row[::-1] for row in img], [(W - x1, y0, W - x0, y1) for x0, y0, x1, y1 in boxes])


@O
def hflip(img, boxes):
    a, b = np.array(img), np.array(boxes)
    W = a.shape[1]
    nb = np.column_stack([W - b[:, 2], b[:, 1], W - b[:, 0], b[:, 3]])
    return (a[:, ::-1].tolist(), [tuple(int(v) for v in r) for r in nb])


Q(None, "Letterbox Resize for YOLO", "Medium", "Keep the aspect ratio, pad the rest",
  "YOLO resizes a W×H image to fit a square of <code>size</code> without distortion: scale = min(size/W, size/H), the resized image is round(W·s) × round(H·s), and it is centred with padding (size − new)/2 on each axis. Return the scale, the new size, the padding and the boxes mapped as x·s + pad_x, y·s + pad_y, all rounded to 4.",
  [((1280, 720, 640, [(100, 50, 300, 250), (640, 360, 1280, 720)]), (0.5, (640, 360), (0.0, 140.0), [(50.0, 165.0, 150.0, 265.0), (320.0, 320.0, 640.0, 500.0)]))],
  ("Arithmetic per box.", "O(b)", "O(b)"),
  ("Vectorised over boxes.", "O(b)", "O(b)"),
  viz=((200, 100, 100, [(0, 0, 200, 100)])))


@B
def letterbox(w, h, size, boxes):
    s = min(size / w, size / h)
    nw, nh = round(w * s), round(h * s)
    px, py = (size - nw) / 2, (size - nh) / 2
    out = [tuple(round(v, 4) for v in (x0 * s + px, y0 * s + py, x1 * s + px, y1 * s + py)) for x0, y0, x1, y1 in boxes]
    return (round(s, 4), (nw, nh), (round(px, 4), round(py, 4)), out)


@O
def letterbox(w, h, size, boxes):
    s = min(size / w, size / h)
    nw, nh = round(w * s), round(h * s)
    pad = np.array([(size - nw) / 2, (size - nh) / 2] * 2)
    out = np.array(boxes) * s + pad
    return (round(s, 4), (nw, nh), (round(float(pad[0]), 4), round(float(pad[1]), 4)), [tuple(r4(r)) for r in out])


Q(None, "Bilinear Upsampling", "Medium", "How decoders grow feature maps",
  "Resize a 2-D grid to out_h × out_w with bilinear interpolation and aligned corners: output pixel (i, j) samples the input at (i·(H−1)/(out_h−1), j·(W−1)/(out_w−1)) and blends the four nearest values. Return the result rounded to 4.",
  [(([[0.0, 10.0], [20.0, 30.0]], 3, 3), [[0.0, 5.0, 10.0], [10.0, 15.0, 20.0], [20.0, 25.0, 30.0]]), (([[1.0, 2.0, 4.0], [3.0, 6.0, 9.0]], 3, 5), [[1.0, 1.5, 2.0, 3.0, 4.0], [2.0, 3.0, 4.0, 5.25, 6.5], [3.0, 4.5, 6.0, 7.5, 9.0]])],
  ("Compute every output pixel with the four-neighbour formula.", "O(out_h · out_w)", "O(out_h · out_w)"),
  ("Interpolate along rows, then columns, with NumPy indexing.", "O(out_h · out_w)", "O(out_h · out_w)"),
  viz=(([[0.0, 2.0]], 1, 3)))


@B
def bilinear(grid, out_h, out_w):
    H, W = len(grid), len(grid[0])
    out = []
    for i in range(out_h):
        y = i * (H - 1) / (out_h - 1) if out_h > 1 else 0.0
        y0 = min(int(y), H - 1)
        y1 = min(y0 + 1, H - 1)
        fy = y - y0
        row = []
        for j in range(out_w):
            x = j * (W - 1) / (out_w - 1) if out_w > 1 else 0.0
            x0 = min(int(x), W - 1)
            x1 = min(x0 + 1, W - 1)
            fx = x - x0
            top = grid[y0][x0] * (1 - fx) + grid[y0][x1] * fx
            bot = grid[y1][x0] * (1 - fx) + grid[y1][x1] * fx
            row.append(round(top * (1 - fy) + bot * fy, 4))
        out.append(row)
    return out


@O
def bilinear(grid, out_h, out_w):
    g = np.array(grid, dtype=float)
    H, W = g.shape
    ys = np.linspace(0, H - 1, out_h) if out_h > 1 else np.zeros(1)
    xs = np.linspace(0, W - 1, out_w) if out_w > 1 else np.zeros(1)
    y0 = np.minimum(ys.astype(int), H - 1); y1 = np.minimum(y0 + 1, H - 1); fy = (ys - y0)[:, None]
    x0 = np.minimum(xs.astype(int), W - 1); x1 = np.minimum(x0 + 1, W - 1); fx = xs - x0
    top = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
    bot = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
    return (top * (1 - fy) + bot * fy).round(4).tolist()


Q(None, "Track Shapes Through a U-Net", "Medium", "Encoder, bottleneck, decoder with skips",
  "A U-Net with padded 3×3 convolutions keeps the size at each level, halves it with max-pooling and doubles the channels (starting at <code>base</code>). The decoder upsamples, concatenates the matching encoder output, and halves the channels. Return the encoder outputs (size, channels), the bottleneck, the decoder's concatenated inputs (size, channels) and the final output (size, classes).",
  [((256, 64, 4, 3), ([(256, 64), (128, 128), (64, 256), (32, 512)], (16, 1024), [(32, 1024), (64, 512), (128, 256), (256, 128)], (256, 3)))],
  ("Simulate level by level.", "O(depth)", "O(depth)"),
  ("Closed form with powers of two.", "O(depth)", "O(depth)"),
  viz=((32, 8, 2, 2)))


@B
def unet_shapes(size, base, depth, classes):
    enc, s, c = [], size, base
    for _ in range(depth):
        enc.append((s, c))
        s, c = s // 2, c * 2
    bottleneck = (s, c)
    dec = []
    for skip_s, skip_c in reversed(enc):
        s, c = s * 2, c // 2
        dec.append((s, c + skip_c))
    return (enc, bottleneck, dec, (s, classes))


@O
def unet_shapes(size, base, depth, classes):
    enc = [(size >> i, base << i) for i in range(depth)]
    dec = [(size >> i, 2 * (base << i)) for i in reversed(range(depth))]
    return (enc, (size >> depth, base << depth), dec, (size, classes))


Q(None, "Receptive Field of a CNN", "Medium", "How much of the image one output sees",
  "Each layer is (kernel, stride, dilation). Start with rf = 1 and jump = 1; each layer adds (k − 1)·dilation·jump to rf, then multiplies jump by the stride. Return the receptive field after every layer.",
  [(([(3, 1, 1), (3, 1, 1), (2, 2, 1), (3, 1, 1), (3, 1, 1), (2, 2, 1), (3, 1, 2), (3, 1, 4)],), [3, 5, 6, 10, 14, 16, 32, 64])],
  ("Update rf and jump in a loop.", "O(L)", "O(L)"),
  ("Cumulative products of strides with NumPy.", "O(L)", "O(L)"),
  viz=(([(3, 1, 1), (3, 2, 1)],)))


@B
def receptive_field(layers):
    rf, jump, out = 1, 1, []
    for k, s, d in layers:
        rf += (k - 1) * d * jump
        jump *= s
        out.append(rf)
    return out


@O
def receptive_field(layers):
    k, s, d = np.array(layers).T
    jumps = np.concatenate([[1], np.cumprod(s)[:-1]])
    return (1 + np.cumsum((k - 1) * d * jumps)).tolist()


Q(None, "Dilated (Atrous) Convolution", "Medium", "A wider view with the same weights",
  "Apply a 2×2 kernel with dilation d (taps d pixels apart) to an image, valid padding, stride 1 (cross-correlation, as deep-learning libraries do). Return the output for each dilation. DeepLab uses this to see more context without shrinking the map.",
  [(([[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12, 13, 14, 15], [16, 17, 18, 19, 20], [21, 22, 23, 24, 25]], [[1, 0], [0, -1]], [1, 2]), [[[-6, -6, -6, -6], [-6, -6, -6, -6], [-6, -6, -6, -6], [-6, -6, -6, -6]], [[-12, -12, -12], [-12, -12, -12], [-12, -12, -12]]])],
  ("Four nested loops.", "O(d · H · W · k²)", "O(H · W)"),
  ("Spread the kernel into a bigger zero kernel, then <code>sliding_window_view</code>.", "O(d · H · W · k²)", "O(H · W · k²)"),
  viz=(([[1, 2, 3], [4, 5, 6], [7, 8, 9]], [[1, 0], [0, 1]], [2])))


@B
def dilated_conv(img, kernel, dilations):
    H, W, k = len(img), len(img[0]), len(kernel)
    out = []
    for d in dilations:
        span = (k - 1) * d + 1
        res = []
        for i in range(H - span + 1):
            row = []
            for j in range(W - span + 1):
                row.append(sum(kernel[a][b] * img[i + a * d][j + b * d] for a in range(k) for b in range(k)))
            res.append(row)
        out.append(res)
    return out


@O
def dilated_conv(img, kernel, dilations):
    from numpy.lib.stride_tricks import sliding_window_view
    a, kk = np.array(img), np.array(kernel)
    out = []
    for d in dilations:
        big = np.zeros(((kk.shape[0] - 1) * d + 1,) * 2, dtype=kk.dtype)
        big[::d, ::d] = kk
        out.append(np.einsum("ijkl,kl->ij", sliding_window_view(a, big.shape), big).tolist())
    return out


Q(None, "Generate Anchor Boxes", "Easy", "Priors for every location",
  "Anchor-based detectors place boxes of several sizes and aspect ratios (r = width / height) at each feature-map cell: w = size·√r, h = size/√r. For a centre (cx, cy), return every (x0, y0, x1, y1) anchor, sizes outer and ratios inner, rounded to 4.",
  [((16, 16, [32, 64], [0.5, 1.0, 2.0]), [(4.6863, -6.6274, 27.3137, 38.6274), (0.0, 0.0, 32.0, 32.0), (-6.6274, 4.6863, 38.6274, 27.3137), (-6.6274, -29.2548, 38.6274, 61.2548), (-16.0, -16.0, 48.0, 48.0), (-29.2548, -6.6274, 61.2548, 38.6274)])],
  ("Nested loops.", "O(s · r)", "O(s · r)"),
  ("<code>np.meshgrid</code> of sizes and ratios.", "O(s · r)", "O(s · r)"),
  viz=((0, 0, [2], [1.0])))


@B
def anchors(cx, cy, sizes, ratios):
    out = []
    for s in sizes:
        for r in ratios:
            w, h = s * math.sqrt(r), s / math.sqrt(r)
            out.append((round(cx - w / 2, 4), round(cy - h / 2, 4), round(cx + w / 2, 4), round(cy + h / 2, 4)))
    return out


@O
def anchors(cx, cy, sizes, ratios):
    S, R = np.meshgrid(sizes, ratios, indexing="ij")
    w, h = (S * np.sqrt(R)).ravel(), (S / np.sqrt(R)).ravel()
    return [tuple(r4(b)) for b in np.column_stack([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2])]


Q(None, "Encode and Decode Box Offsets", "Medium", "What the regression head predicts",
  "Detectors predict offsets from an anchor, not raw coordinates: dx = (gx − ax)/aw, dy = (gy − ay)/ah, dw = log(gw/aw), dh = log(gh/ah), with boxes as (cx, cy, w, h). For each (anchor, ground truth) pair return the offsets, and the box decoded back from them, rounded to 4.",
  [(([((50.0, 50.0, 32.0, 32.0), (54.0, 46.0, 40.0, 24.0)), ((100.0, 80.0, 64.0, 32.0), (100.0, 80.0, 64.0, 32.0))],), [((0.125, -0.125, 0.2231, -0.2877), (54.0, 46.0, 40.0, 24.0)), ((0.0, 0.0, 0.0, 0.0), (100.0, 80.0, 64.0, 32.0))])],
  ("The formulas per pair.", "O(n)", "O(n)"),
  ("Vectorised over all pairs.", "O(n)", "O(n)"),
  viz=(([((0.0, 0.0, 2.0, 2.0), (1.0, 0.0, 4.0, 2.0))],)))


@B
def box_offsets(pairs):
    out = []
    for (ax, ay, aw, ah), (gx, gy, gw, gh) in pairs:
        d = ((gx - ax) / aw, (gy - ay) / ah, math.log(gw / aw), math.log(gh / ah))
        back = (ax + d[0] * aw, ay + d[1] * ah, aw * math.exp(d[2]), ah * math.exp(d[3]))
        out.append((tuple(round(v, 4) for v in d), tuple(round(v, 4) for v in back)))
    return out


@O
def box_offsets(pairs):
    a = np.array([p[0] for p in pairs]); g = np.array([p[1] for p in pairs])
    d = np.column_stack([(g[:, :2] - a[:, :2]) / a[:, 2:], np.log(g[:, 2:] / a[:, 2:])])
    back = np.column_stack([a[:, :2] + d[:, :2] * a[:, 2:], a[:, 2:] * np.exp(d[:, 2:])])
    return [(tuple(r4(x)), tuple(r4(y))) for x, y in zip(d, back)]


Q(None, "Focal Loss", "Medium", "Stop easy background boxes from dominating",
  "A detector sees thousands of easy negatives. Focal loss −α_t·(1 − p_t)^γ·log p_t shrinks the loss of confident, correct predictions (p_t = p for positives, 1 − p for negatives; α_t = α or 1 − α). Return the per-example focal losses, their mean, and the plain cross-entropy mean for comparison, rounded to 4.",
  [(([0.9, 0.6, 0.1, 0.05, 0.3], [1, 1, 0, 0, 0], 2.0, 0.25), ([0.0003, 0.0204, 0.0008, 0.0001, 0.0241], 0.0091, 0.2259))],
  ("A loop with the formula.", "O(n)", "O(n)"),
  ("Vectorised with <code>np.where</code>.", "O(n)", "O(n)"),
  viz=(([0.8, 0.2], [1, 0], 2.0, 0.25)))


@B
def focal_loss(p, y, gamma, alpha):
    fl, ce = [], []
    for pi, yi in zip(p, y):
        pt = pi if yi == 1 else 1 - pi
        at = alpha if yi == 1 else 1 - alpha
        ce.append(-math.log(pt))
        fl.append(-at * (1 - pt) ** gamma * math.log(pt))
    return ([round(v, 4) for v in fl], round(sum(fl) / len(fl), 4), round(sum(ce) / len(ce), 4))


@O
def focal_loss(p, y, gamma, alpha):
    p, y = np.array(p), np.array(y)
    pt = np.where(y == 1, p, 1 - p)
    at = np.where(y == 1, alpha, 1 - alpha)
    fl = -at * (1 - pt) ** gamma * np.log(pt)
    return (r4(fl), round(float(fl.mean()), 4), round(float(-np.log(pt).mean()), 4))


Q(None, "Detection Average Precision", "Hard", "The AP behind mAP",
  "Detections of one class are sorted by score; each was already marked true or false positive (IoU ≥ 0.5 with an unmatched ground truth). Compute precision and recall after each detection, make precision non-increasing from the right (the interpolation), and sum (Δrecall × precision). Return the precisions, recalls and AP, rounded to 4. mAP averages AP over classes (and, for COCO, over IoU thresholds 0.5–0.95).",
  [(([0.95, 0.9, 0.85, 0.8, 0.7, 0.6, 0.5], [1, 1, 0, 1, 0, 1, 0], 5), ([1.0, 1.0, 0.6667, 0.75, 0.6, 0.6667, 0.5714], [0.2, 0.4, 0.4, 0.6, 0.6, 0.8, 0.8], 0.6833))],
  ("Recompute counts for each prefix and take maxima of the tails.", "O(n²)", "O(n)"),
  ("Cumulative sums and <code>np.maximum.accumulate</code> on the reversed precisions.", "O(n log n)", "O(n)"),
  viz=(([0.9, 0.8], [1, 0], 1)))


@B
def det_ap(scores, is_tp, n_gt):
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    prec, rec = [], []
    for k in range(1, len(order) + 1):
        tp = sum(is_tp[i] for i in order[:k])
        prec.append(tp / k)
        rec.append(tp / n_gt)
    ap, prev = 0.0, 0.0
    for i in range(len(prec)):
        ap += (rec[i] - prev) * max(prec[i:])
        prev = rec[i]
    return ([round(v, 4) for v in prec], [round(v, 4) for v in rec], round(ap, 4))


@O
def det_ap(scores, is_tp, n_gt):
    o = np.argsort(-np.array(scores), kind="stable")
    tp = np.cumsum(np.array(is_tp)[o])
    prec, rec = tp / np.arange(1, len(o) + 1), tp / n_gt
    interp = np.maximum.accumulate(prec[::-1])[::-1]
    return (r4(prec), r4(rec), round(float((np.diff(np.concatenate([[0], rec])) * interp).sum()), 4))


Q(None, "Find Keypoints in a Heatmap", "Medium", "Pose estimation outputs",
  "Pose models predict one heatmap per joint. Return, for each heatmap, the argmax location (x, y) (first in row order) and the soft-argmax — the expected (x, y) under a softmax of the heatmap values — rounded to 4. Soft-argmax gives sub-pixel positions and is differentiable.",
  [(([[[0.0, 0.1, 0.0], [0.2, 3.0, 1.0], [0.0, 0.5, 0.0]], [[2.0, 2.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]],), [((1, 1), (1.0486, 1.0177)), ((0, 0), (0.7066, 0.4133))])],
  ("Scan every pixel; sum exp-weighted coordinates.", "O(J · H · W)", "O(1)"),
  ("<code>np.unravel_index</code> and a softmax over the flattened map.", "O(J · H · W)", "O(H · W)"),
  viz=(([[[0.0, 1.0], [0.0, 0.0]]],)))


@B
def keypoints(heatmaps):
    out = []
    for hm in heatmaps:
        best = (0, 0)
        for y, row in enumerate(hm):
            for x, v in enumerate(row):
                if v > hm[best[1]][best[0]]:
                    best = (x, y)
        m = max(max(r) for r in hm)
        z = sx = sy = 0.0
        for y, row in enumerate(hm):
            for x, v in enumerate(row):
                e = math.exp(v - m)
                z, sx, sy = z + e, sx + e * x, sy + e * y
        out.append((best, (round(sx / z, 4), round(sy / z, 4))))
    return out


@O
def keypoints(heatmaps):
    out = []
    for hm in heatmaps:
        a = np.array(hm, dtype=float)
        y, x = np.unravel_index(a.argmax(), a.shape)
        p = np.exp(a - a.max()); p /= p.sum()
        ys, xs = np.indices(a.shape)
        out.append(((int(x), int(y)), (round(float((p * xs).sum()), 4), round(float((p * ys).sum()), 4))))
    return out


Q(None, "Grad-CAM Heatmap", "Medium", "Where did the model look?",
  "Grad-CAM weights each feature map A_k of the last conv layer by the mean of the class score's gradient over that map, sums them, and applies ReLU; the result is divided by its maximum (if positive). Return the channel weights and the heatmap, rounded to 4. It's the standard way to explain a CNN's decision.",
  [(([[[1.0, 2.0], [0.0, 1.0]], [[0.0, 1.0], [3.0, 1.0]]], [[[0.5, 0.5], [0.5, 0.5]], [[-0.2, -0.2], [-0.2, -0.2]]]), ([0.5, -0.2], [[0.625, 1.0], [0.0, 0.375]]))],
  ("Means and weighted sums in loops.", "O(K · H · W)", "O(H · W)"),
  ("<code>grads.mean((1, 2))</code> and <code>np.tensordot</code>.", "O(K · H · W)", "O(H · W)"),
  viz=(([[[1.0, 0.0]]], [[[1.0, 1.0]]])))


@B
def grad_cam(acts, grads):
    K, H, W = len(acts), len(acts[0]), len(acts[0][0])
    w = [sum(sum(r) for r in grads[k]) / (H * W) for k in range(K)]
    cam = [[max(0.0, sum(w[k] * acts[k][i][j] for k in range(K))) for j in range(W)] for i in range(H)]
    m = max(max(r) for r in cam)
    if m > 0:
        cam = [[v / m for v in r] for r in cam]
    return ([round(v, 4) for v in w], [[round(v, 4) for v in r] for r in cam])


@O
def grad_cam(acts, grads):
    A, G = np.array(acts), np.array(grads)
    w = G.mean((1, 2))
    cam = np.maximum(np.tensordot(w, A, axes=1), 0)
    if cam.max() > 0:
        cam = cam / cam.max()
    return (r4(w), cam.round(4).tolist())


Q(None, "CLIP Zero-Shot Classification", "Medium", "Classify with labels written as text",
  "CLIP embeds the image and prompts like 'a photo of a cat' in the same space. Normalise all vectors, take cosine similarities, divide by the temperature and softmax. Return the predicted label and the probabilities, rounded to 4. New classes need only new prompts, no retraining.",
  [(([0.9, 0.1, 0.3], [[1.0, 0.0, 0.2], [0.1, 1.0, 0.0], [0.5, 0.5, 0.5]], ["cat", "dog", "bird"], 0.1), ('cat', [0.8805, 0.0003, 0.1191]))],
  ("Norms, dots and softmax by hand.", "O(c · d)", "O(c)"),
  ("Matrix-vector product of normalised arrays.", "O(c · d)", "O(c · d)"),
  viz=(([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], ["a", "b"], 1.0)))


@B
def clip_zero_shot(img, texts, labels, temp):
    norm = lambda v: [x / math.sqrt(sum(y * y for y in v)) for x in v]
    i = norm(img)
    logits = [sum(a * b for a, b in zip(i, norm(t))) / temp for t in texts]
    m = max(logits)
    e = [math.exp(l - m) for l in logits]
    p = [v / sum(e) for v in e]
    return (labels[p.index(max(p))], [round(v, 4) for v in p])


@O
def clip_zero_shot(img, texts, labels, temp):
    i = np.array(img); i = i / np.linalg.norm(i)
    T = np.array(texts); T = T / np.linalg.norm(T, axis=1, keepdims=True)
    z = T @ i / temp
    p = np.exp(z - z.max()); p /= p.sum()
    return (labels[int(p.argmax())], r4(p))


Q(None, "Class Weights for Rare Pixels", "Easy", "Median-frequency balancing",
  "Road scenes are mostly road and sky; poles and people are rare. Compute each class's pixel frequency over all masks, then weight w_c = median(freq) / freq_c so rare classes count more in the loss. Return frequencies and weights, rounded to 4.",
  [(([[[0, 0, 0, 1], [0, 0, 1, 1], [2, 0, 0, 0]], [[0, 0, 3, 3], [0, 1, 1, 1], [0, 0, 0, 0]]], 4), ([0.625, 0.25, 0.0417, 0.0833], [0.2667, 0.6667, 4.0, 2.0]))],
  ("Count with loops; sort for the median.", "O(n · H · W)", "O(k)"),
  ("<code>np.bincount</code> and <code>np.median</code>.", "O(n · H · W)", "O(n · H · W)"),
  viz=(([[[0, 1], [0, 0]]], 2)))


@B
def class_weights(masks, k):
    counts = [0] * k
    total = 0
    for m in masks:
        for row in m:
            for v in row:
                counts[v] += 1
                total += 1
    freq = [c / total for c in counts]
    s = sorted(freq)
    med = s[k // 2] if k % 2 else (s[k // 2 - 1] + s[k // 2]) / 2
    return ([round(f, 4) for f in freq], [round(med / f, 4) for f in freq])


@O
def class_weights(masks, k):
    freq = np.bincount(np.array(masks).ravel(), minlength=k) / np.array(masks).size
    return (r4(freq), r4(np.median(freq) / freq))
