import torch
import torch.nn as nn
from torchvision import transforms, datasets
from torch.utils.data import DataLoader
from models.simple_cnn import SimpleCNN
from PIL import Image
import os
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# -------------------------------------------------
# Load the trained global model
# -------------------------------------------------
def load_global_model(model_path="global_model.pth"):
    model = SimpleCNN(num_classes=2)
    model.load_state_dict(torch.load(model_path, map_location=DEVICE))
    model.to(DEVICE)
    model.eval()
    print("[INFO] Global model loaded successfully.")
    return model

# -------------------------------------------------
# Predict a single image
# -------------------------------------------------
def predict_one_image(model, image_path, class_names):
    transform = transforms.Compose([
        transforms.Resize((64, 64)),
        transforms.ToTensor(),
        transforms.Normalize((0.5,0.5,0.5),(0.5,0.5,0.5))
    ])

    image = Image.open(image_path).convert("RGB")
    img_tensor = transform(image).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        outputs = model(img_tensor)
        _, predicted = torch.max(outputs, 1)

    print(f"[PREDICTION] {image_path} → {class_names[predicted.item()]}")
    return class_names[predicted.item()]

# -------------------------------------------------
# Evaluate model with full metrics
# -------------------------------------------------
def evaluate_model(model, test_dir):
    transform = transforms.Compose([
        transforms.Resize((64, 64)),
        transforms.ToTensor(),
        transforms.Normalize((0.5,0.5,0.5),(0.5,0.5,0.5))
    ])

    dataset = datasets.ImageFolder(test_dir, transform=transform)
    loader = DataLoader(dataset, batch_size=32, shuffle=False)

    class_names = dataset.classes  # ["non_recyclable", "recyclable"]
    print(f"[INFO] Detected classes: {class_names}")

    all_labels = []
    all_predictions = []

    with torch.no_grad():
        for images, labels in loader:
            images = images.to(DEVICE)
            outputs = model(images)
            _, preds = torch.max(outputs, 1)

            all_labels.extend(labels.cpu().numpy())
            all_predictions.extend(preds.cpu().numpy())

    # -------------------------------
    # Classification report
    # -------------------------------
    print("\n===== Classification Report =====")
    print(classification_report(all_labels, all_predictions, target_names=class_names))

    # -------------------------------
    # Confusion matrix
    # -------------------------------
    cm = confusion_matrix(all_labels, all_predictions)
    print("===== Confusion Matrix =====")
    print(cm)

    # -------------------------------
    # Overall accuracy
    # -------------------------------
    accuracy = np.mean(np.array(all_labels) == np.array(all_predictions)) * 100
    print(f"\n[RESULT] Overall Accuracy: {accuracy:.2f}%")

    return accuracy, cm

# -------------------------------------------------
# Main
# -------------------------------------------------
if __name__ == "__main__":
    model = load_global_model("global_model.pth")

    # ---------------------------------------------------------
    # 1. Predict SINGLE IMAGE (optional)
    # ---------------------------------------------------------
    example_image = "test_images/example.jpg"
    if os.path.exists(example_image):
        print("\n[INFO] Running single-image test...")
        # Load dataset to get class names
        dataset_for_classes = datasets.ImageFolder("data/test", transform=transforms.ToTensor())
        class_list = dataset_for_classes.classes
        predict_one_image(model, example_image, class_list)
    else:
        print("[WARNING] No test image found at test_images/example.jpg — skipping single-image prediction")

    # ---------------------------------------------------------
    # 2. Evaluate FULL TEST SET
    # ---------------------------------------------------------
    print("\n[INFO] Evaluating full test dataset...")
    evaluate_model(model, "data/test")
