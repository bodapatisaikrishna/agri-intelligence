"""Transfer-learning training for leaf disease classification.

EfficientNet-B0 pretrained on ImageNet, fine-tuned on the PlantVillage subset
downloaded by vision/download_data.py. MPS-accelerated on Apple Silicon.

Honest protocol: stratified 70/15/15 train/val/test split; the test set is
never seen during training or model selection. Saves the best-val checkpoint,
the class list, honest metrics, and a confusion matrix.

Run:  python -m vision.train
"""
from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "vision", "data")
OUT = os.path.join(ROOT, "vision", "artifacts")
REPORTS = os.path.join(ROOT, "reports")
SEED = 42
EPOCHS = 6
BATCH = 32
IMG = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def stratified_split(targets, fracs=(0.7, 0.15, 0.15), seed=SEED):
    rng = np.random.default_rng(seed)
    targets = np.array(targets)
    train, val, test = [], [], []
    for c in np.unique(targets):
        idx = np.where(targets == c)[0]
        rng.shuffle(idx)
        n = len(idx)
        n_tr = int(fracs[0] * n)
        n_va = int(fracs[1] * n)
        train += idx[:n_tr].tolist()
        val += idx[n_tr:n_tr + n_va].tolist()
        test += idx[n_tr + n_va:].tolist()
    return train, val, test


def build_model(n_classes: int) -> nn.Module:
    m = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    in_feat = m.classifier[1].in_features
    m.classifier[1] = nn.Linear(in_feat, n_classes)
    return m


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(REPORTS, exist_ok=True)
    torch.manual_seed(SEED)
    device = get_device()
    print("Device:", device)

    eval_tf = transforms.Compose([
        transforms.Resize((IMG, IMG)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    train_tf = transforms.Compose([
        transforms.Resize((IMG, IMG)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(20),
        transforms.ColorJitter(0.2, 0.2, 0.2),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    base = datasets.ImageFolder(DATA)  # transform set per-split below
    classes = base.classes
    tr_idx, va_idx, te_idx = stratified_split(base.targets)

    train_ds = Subset(datasets.ImageFolder(DATA, transform=train_tf), tr_idx)
    val_ds = Subset(datasets.ImageFolder(DATA, transform=eval_tf), va_idx)
    test_ds = Subset(datasets.ImageFolder(DATA, transform=eval_tf), te_idx)

    train_dl = DataLoader(train_ds, batch_size=BATCH, shuffle=True, num_workers=0)
    val_dl = DataLoader(val_ds, batch_size=BATCH, num_workers=0)
    test_dl = DataLoader(test_ds, batch_size=BATCH, num_workers=0)
    print(f"{len(classes)} classes | train {len(tr_idx)} val {len(va_idx)} test {len(te_idx)}")

    model = build_model(len(classes)).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)

    def evaluate(dl):
        model.eval()
        ys, ps = [], []
        with torch.no_grad():
            for x, y in dl:
                out = model(x.to(device))
                ps += out.argmax(1).cpu().tolist()
                ys += y.tolist()
        return ys, ps

    import time
    best_val = -1.0
    n_batches = len(train_dl)
    for epoch in range(1, EPOCHS + 1):
        model.train()
        running = 0.0
        t0 = time.time()
        for bi, (x, y) in enumerate(train_dl, 1):
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            loss = criterion(model(x), y)
            loss.backward()
            optimizer.step()
            running += loss.item() * x.size(0)
            if bi % 10 == 0 or bi == n_batches:
                print(f"  epoch {epoch} batch {bi}/{n_batches} "
                      f"({(time.time()-t0):.1f}s)", flush=True)
        ys, ps = evaluate(val_dl)
        val_acc = accuracy_score(ys, ps)
        print(f"epoch {epoch}/{EPOCHS}  loss={running/len(tr_idx):.4f}  "
              f"val_acc={val_acc:.4f}  ({(time.time()-t0):.1f}s)", flush=True)
        if val_acc > best_val:
            best_val = val_acc
            torch.save(model.state_dict(), os.path.join(OUT, "disease_efficientnet_b0.pt"))

    # Reload best checkpoint, report honest test metrics.
    model.load_state_dict(torch.load(os.path.join(OUT, "disease_efficientnet_b0.pt"),
                                     map_location=device))
    ys, ps = evaluate(test_dl)
    test_acc = accuracy_score(ys, ps)
    test_f1 = f1_score(ys, ps, average="macro")

    with open(os.path.join(OUT, "classes.json"), "w") as fh:
        json.dump(classes, fh, indent=2)
    metrics = {
        "model": "efficientnet_b0 (transfer learning)",
        "best_val_accuracy": round(float(best_val), 4),
        "test_accuracy": round(float(test_acc), 4),
        "test_macro_f1": round(float(test_f1), 4),
        "n_classes": len(classes),
        "n_train": len(tr_idx), "n_val": len(va_idx), "n_test": len(te_idx),
        "note": "Test split held out from training and model selection.",
    }
    with open(os.path.join(REPORTS, "vision_metrics.json"), "w") as fh:
        json.dump(metrics, fh, indent=2)

    cm = confusion_matrix(ys, ps)
    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(classes))); ax.set_yticks(range(len(classes)))
    ax.set_xticklabels(classes, rotation=90, fontsize=6)
    ax.set_yticklabels(classes, fontsize=6)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    ax.set_title(f"Leaf disease — test acc={test_acc:.3f}, macro-F1={test_f1:.3f}")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS, "vision_confusion_matrix.png"), dpi=120)
    plt.close(fig)

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
