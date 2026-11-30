from lib import *
import numpy as np
import matplotlib.pyplot as plt

LESSON("Basics", "The computer-vision tasks", """
<p>Topic 3 covered how CNNs classify a whole image. Real vision products need more:</p>
<table>
<tr><th>Task</th><th>Output</th><th>Typical models</th><th>Metric</th></tr>
<tr><td>Classification</td><td>one label per image</td><td>ResNet, EfficientNet, ViT, ConvNeXt</td><td>accuracy, top-5</td></tr>
<tr><td>Detection</td><td>boxes + labels</td><td>YOLO, Faster R-CNN, RetinaNet, DETR</td><td>mAP</td></tr>
<tr><td>Semantic segmentation</td><td>a class per pixel</td><td>U-Net, DeepLab, SegFormer</td><td>mIoU, Dice</td></tr>
<tr><td>Instance / panoptic segmentation</td><td>a mask per object</td><td>Mask R-CNN, Mask2Former, SAM</td><td>mask AP, PQ</td></tr>
<tr><td>Pose estimation</td><td>keypoints per person</td><td>HRNet, YOLO-pose</td><td>OKS / PCK</td></tr>
<tr><td>Zero-shot / open vocabulary</td><td>labels from text prompts</td><td>CLIP, OWL-ViT, Grounding DINO</td><td>accuracy, AP</td></tr>
</table>
<p>Segmentation is judged with <b>mIoU</b> and <b>Dice</b>, never plain pixel accuracy: a model predicting "background" everywhere can score 95% pixel accuracy.</p>
""", practice=["Pixel Accuracy and Mean IoU", "Dice Score and Soft Dice Loss", "Class Weights for Rare Pixels"])


LESSON("Core", "Working with masks and boxes", """
<p>Much of a vision engineer's job is moving labels between formats correctly:</p>
<ul>
<li><b>Connected components</b> split a binary mask into separate objects, which gives counts and per-object boxes.</li>
<li><b>Run-length encoding</b> stores masks compactly (COCO's <code>segmentation</code> field, many Kaggle competitions).</li>
<li><b>Preprocessing</b> must match the backbone: scale to [0, 1], normalise with the training mean and std, channels first.</li>
<li><b>Augmentations</b> (flip, crop, resize, rotate, colour jitter, mosaic) must transform boxes, masks and keypoints together with the image.</li>
<li>YOLO <b>letterboxes</b>: resize keeping the aspect ratio and pad to a square, then undo it on the predictions.</li>
</ul>
<pre><code class="py">import albumentations as A
aug = A.Compose([A.HorizontalFlip(p=0.5), A.RandomResizedCrop(512, 512), A.Normalize()],
                bbox_params=A.BboxParams(format="pascal_voc", label_fields=["labels"]))
out = aug(image=img, mask=mask, bboxes=boxes, labels=labels)
</code></pre>
""", practice=["Count Objects With Connected Components", "Bounding Box From a Mask", "Run-Length Encode a Mask", "Normalise an Image for a Pretrained Model", "Flip an Image and Its Boxes", "Letterbox Resize for YOLO"])


LESSON("Core", "Segmentation networks", """
<p>A segmentation network must output a full-resolution map. <b>U-Net</b> does it with an encoder that shrinks the image and grows channels, a decoder that <b>upsamples</b> (bilinear or transposed convolution) and <b>skip connections</b> that concatenate the encoder's fine detail back in. Medical imaging, satellite and defect detection still use it widely.</p>
<ul>
<li>The <b>receptive field</b> is how much of the input one output pixel can see. Segmentation needs a large one to know context.</li>
<li><b>Dilated (atrous) convolutions</b> (DeepLab) widen the receptive field without pooling, keeping resolution.</li>
<li>Train with cross-entropy + Dice loss, and class weights when some classes are rare.</li>
</ul>
<pre><code class="py">import segmentation_models_pytorch as smp
model = smp.Unet("resnet34", encoder_weights="imagenet", classes=3)
loss = smp.losses.DiceLoss("multiclass")
</code></pre>
""", practice=["Bilinear Upsampling", "Track Shapes Through a U-Net", "Receptive Field of a CNN", "Dilated (Atrous) Convolution"])


@LD
def receptive_picture():
    layers = [(3, 1, 1), (3, 1, 1), (2, 2, 1), (3, 1, 1), (3, 1, 1), (2, 2, 1), (3, 1, 2), (3, 1, 4)]
    rf, jump, out = 1, 1, []
    for k, s, d in layers:
        rf += (k - 1) * d * jump
        jump *= s
        out.append(rf)
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(range(1, len(out) + 1), out, "o-")
    ax.set_xlabel("layer"); ax.set_ylabel("receptive field (pixels)")
    ax.set_title("Pooling and dilation make the receptive field grow fast")
    fig.tight_layout()


LESSON("Advanced", "How detectors work", """
<p>Classic detectors slide over a feature map and, at every cell, score several <b>anchor boxes</b> and predict <b>offsets</b> (dx, dy, dw, dh) that move each anchor onto an object. Duplicates are removed with NMS (see the Applied ML topic).</p>
<ul>
<li><b>Two-stage</b> (Faster R-CNN): propose regions, then classify them. Accurate, slower.</li>
<li><b>One-stage</b> (YOLO, RetinaNet, SSD): predict everything in one pass. RetinaNet introduced <b>focal loss</b> so the thousands of easy background anchors don't swamp training.</li>
<li><b>Anchor-free</b> (FCOS, YOLOv8+) predict distances to box edges; <b>DETR</b>-style transformers predict a set of boxes directly, no NMS.</li>
<li>Evaluate with <b>mAP</b>: AP per class from the interpolated precision–recall curve, averaged over classes (COCO also averages IoU 0.5–0.95).</li>
</ul>
<pre><code class="py">from ultralytics import YOLO
model = YOLO("yolov8n.pt")
model.train(data="my_data.yaml", epochs=50, imgsz=640)
metrics = model.val()          # metrics.box.map50, metrics.box.map
</code></pre>
""", practice=["Generate Anchor Boxes", "Encode and Decode Box Offsets", "Focal Loss", "Detection Average Precision"])


LESSON("Advanced", "Keypoints, explanations and foundation models", """
<ul>
<li><b>Pose estimation</b> predicts a heatmap per joint; the peak (or a differentiable soft-argmax) gives its position.</li>
<li><b>Grad-CAM</b> shows which regions drove a prediction: weight the last conv layer's maps by their average gradient. Use it to catch models that learned shortcuts (a watermark, a ruler in medical photos).</li>
<li><b>CLIP</b> learned images and text in one embedding space, so you can classify with text prompts and no training. <b>SAM</b> segments anything from a point or box prompt; <b>DINOv2</b> gives strong general-purpose features.</li>
</ul>
<pre><code class="py">import open_clip, torch
model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
tok = open_clip.get_tokenizer("ViT-B-32")
with torch.no_grad():
    img = model.encode_image(preprocess(pil_image).unsqueeze(0))
    txt = model.encode_text(tok(["a photo of a cat", "a photo of a dog"]))
    probs = (100 * img @ txt.T / (img.norm() * txt.norm(dim=-1))).softmax(-1)
</code></pre>
""", practice=["Find Keypoints in a Heatmap", "Grad-CAM Heatmap", "CLIP Zero-Shot Classification"])
