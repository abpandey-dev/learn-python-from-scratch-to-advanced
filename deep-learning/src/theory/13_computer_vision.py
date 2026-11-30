from lib import *

THEORY("Which vision approach when?", """
<table>
<tr><th>Need</th><th>Good choice</th></tr>
<tr><td>Real-time detection on edge devices</td><td>YOLO (n/s sizes), exported to ONNX or TensorRT</td></tr>
<tr><td>Highest detection accuracy</td><td>two-stage or DETR-family detectors (Co-DETR, RT-DETR for speed)</td></tr>
<tr><td>Pixel masks with little data (medical, defects)</td><td>U-Net with a pretrained encoder, Dice + cross-entropy loss</td></tr>
<tr><td>Labelling masks quickly</td><td>SAM prompted with points or boxes, then human correction</td></tr>
<tr><td>New classes without training</td><td>CLIP zero-shot, or open-vocabulary detectors (OWL-ViT, Grounding DINO)</td></tr>
<tr><td>Few labelled images</td><td>fine-tune a pretrained backbone (DINOv2, ConvNeXt, ViT) with strong augmentation</td></tr>
</table>
""")

FAQ("Why use mIoU or Dice instead of pixel accuracy?", "<p>Background usually dominates, so predicting background everywhere scores high pixel accuracy. IoU and Dice measure overlap per class, so small objects count. Dice = 2·IoU/(1 + IoU), so they rank models the same way.</p>")
FAQ("Why does U-Net need skip connections?", "<p>Pooling throws away fine spatial detail. Concatenating the encoder's high-resolution features into the decoder restores sharp boundaries while keeping the deep layers' context.</p>")
FAQ("One-stage vs two-stage detectors?", "<p>Two-stage detectors propose regions then classify them, which is accurate but slower. One-stage detectors predict boxes and classes in one pass, which is fast; focal loss closed most of the accuracy gap.</p>")
FAQ("What does mAP@0.5:0.95 mean?", "<p>AP computed at IoU thresholds 0.5, 0.55, …, 0.95 and averaged, then averaged over classes. It rewards precise localisation, unlike mAP@0.5.</p>")
FAQ("How do you handle class imbalance in segmentation?", "<p>Class-weighted cross-entropy (e.g. median-frequency weights), Dice or focal loss, oversampling images with rare classes, and cropping around rare objects.</p>")
FAQ("How would you debug a vision model that scores well offline but fails in production?", "<p>Check preprocessing matches training (colour order, normalisation, resize), look at Grad-CAM for shortcuts, compare the input distribution (lighting, cameras, resolution), and test on a fresh labelled sample from production.</p>")
